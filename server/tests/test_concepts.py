import os

os.environ["SIM_DELAY"] = "off"

from concurrent.futures import ThreadPoolExecutor  # noqa: E402
from datetime import date, timedelta  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

import schemas  # noqa: E402
import store  # noqa: E402
from helpers import MECHANIC, OWNER, ensure  # noqa: E402
from main import app  # noqa: E402

client, owner, mech = TestClient(app), TestClient(app), TestClient(app)


def setup_function():
    store.reset()
    ensure(client)
    ensure(owner, OWNER)
    ensure(mech, MECHANIC)


def job_body(reg="KA 09 ZZ 1111", phone="9000000000"):
    return {"customer": {"name": "Test User", "phone": phone}, "vehicle": {"registration": reg, "make": "Tata", "model": "Tiago", "year": 2020},
            "complaint": "Brake noise", "priority": "Normal", "promisedDate": (date.today() + timedelta(days=2)).isoformat()}


# ---- roles (they come from the logged-in account, not from a header)
def test_owner_cannot_create_jobs():
    r = owner.post("/api/jobs", json=job_body())
    assert r.status_code == 403 and "Owner" in r.json()["error"]["message"]


def test_mechanic_cannot_take_payment_or_hand_over():
    assert mech.post("/api/jobs/j6/pay", json={"method": "UPI"}).status_code == 403
    client.post("/api/jobs/j6/pay", json={"method": "UPI"})
    assert mech.patch("/api/jobs/j6", json={"status": "Delivered"}).status_code == 403


# ---- optimistic concurrency
def test_stale_version_is_a_conflict():
    v = client.get("/api/jobs/j1").json()["version"]
    ok = client.patch("/api/jobs/j1", json={"priority": "Low"}, headers={"If-Match": str(v)})
    assert ok.status_code == 200 and ok.json()["version"] == v + 1
    stale = client.patch("/api/jobs/j1", json={"priority": "Normal"}, headers={"If-Match": str(v)})
    assert stale.status_code == 409 and "changed by someone else" in stale.json()["error"]["message"]


# ---- audit log
def test_changes_are_recorded_in_history_and_activity():
    client.patch("/api/jobs/j1", json={"status": "In progress"})
    client.post("/api/jobs/j1/lines", json={"serviceId": "s1", "qty": 1})
    events = client.get("/api/jobs/j1/history").json()
    assert [e["action"] for e in events] == ["line_added", "status"]
    assert events[1]["detail"] == "Received → In progress"
    assert len(client.get("/api/activity?limit=1").json()) == 1


# ---- idempotency
def test_same_key_creates_one_job():
    first = client.post("/api/jobs", json=job_body(), headers={"Idempotency-Key": "abc"})
    second = client.post("/api/jobs", json=job_body(), headers={"Idempotency-Key": "abc"})
    assert first.json()["id"] == second.json()["id"] and second.headers["Idempotent-Replay"] == "true"
    assert client.get("/api/jobs").headers["X-Total-Count"] == "11"


def test_retried_payment_is_not_refused():
    first = client.post("/api/jobs/j6/pay", json={"method": "UPI"}, headers={"Idempotency-Key": "k1"})
    again = client.post("/api/jobs/j6/pay", json={"method": "UPI"}, headers={"Idempotency-Key": "k1"})
    assert first.status_code == 200 and again.status_code == 200
    assert client.post("/api/jobs/j6/pay", json={"method": "UPI"}).status_code == 409  # no key: a real double payment


# ---- parts stock
def test_parts_stock_goes_down_and_comes_back():
    battery = next(p for p in client.get("/api/parts").json() if p["id"] == "p4")
    assert battery["stock"] == 2 and battery["lowStock"] is True
    assert client.post("/api/jobs/j1/lines", json={"serviceId": "p4", "qty": 3}).status_code == 409
    job = client.post("/api/jobs/j1/lines", json={"serviceId": "p4", "qty": 2}).json()
    assert next(p for p in client.get("/api/parts").json() if p["id"] == "p4")["stock"] == 0
    client.delete(f"/api/jobs/j1/lines/{job['lines'][0]['id']}")
    assert next(p for p in client.get("/api/parts").json() if p["id"] == "p4")["stock"] == 2


# ---- reports, paging, sorting
def test_revenue_report_and_validation():
    days = client.get("/api/reports/revenue?days=3").json()
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    assert next(d for d in days if d["date"] == yesterday)["revenue"] == 3540
    r = client.get("/api/reports/revenue?days=0")
    assert r.status_code == 422 and "days" in r.json()["error"]["fields"]


def test_paging_sorting_and_total_count():
    r = client.get("/api/jobs?limit=3&sort=promisedDate&order=desc")
    dates = [j["promisedDate"] for j in r.json()]
    assert len(dates) == 3 and dates == sorted(dates, reverse=True) and r.headers["X-Total-Count"] == "10"
    assert client.get("/api/jobs?sort=colour").status_code == 422
    assert all(j["unpaid"] for j in client.get("/api/jobs?unpaid=true").json())


# ---- tracing, docs, concurrency
def test_health_and_tracing_headers():
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["status"] == "ok" and r.headers["X-Request-ID"] and "X-Process-Time-Ms" in r.headers


def test_openapi_describes_real_response_models():
    schema = client.get("/openapi.json").json()["components"]["schemas"]
    assert {"JobOut", "DashboardOut", "EventOut"} <= set(schema) and "subtotal" in schema["JobOut"]["properties"]


def test_concurrent_creates_get_unique_job_numbers():
    def make(i):
        p = schemas.JobCreate(customer={"name": "T", "phone": f"90000000{i:02d}"}, vehicle={"registration": f"KA 09 ZZ {1000 + i}", "make": "a", "model": "b", "year": 2020},
                              complaint="Noise here", promisedDate=date.today() + timedelta(days=1))
        return store.create_job(p, "Advisor")["number"]
    with ThreadPoolExecutor(8) as ex:
        numbers = list(ex.map(make, range(30)))
    assert len(set(numbers)) == 30
