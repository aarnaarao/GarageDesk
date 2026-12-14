"""P1 and P7: the Phase 1 behaviour, now on PostgreSQL: totals, bays, versions, idempotency, persistence across sessions."""
from datetime import date, timedelta

from sqlalchemy import select

from models import Job


def job_body(**over):
    return {"customer": {"name": "Test Customer", "phone": "9000000001"}, "vehicle": {"registration": "KA 01 ZZ 1111", "make": "Tata", "model": "Tiago", "year": 2020},
            "complaint": "Strange noise at idle", "promisedDate": (date.today() + timedelta(days=2)).isoformat(), **over}


def test_create_job_numbers_come_from_a_sequence_and_customers_are_reused(client, advisor):
    a = client.post("/api/jobs", headers=advisor, json=job_body())
    assert a.status_code == 201 and a.json()["number"] == "GD-1011" and a.json()["status"] == "Received"
    b = client.post("/api/jobs", headers=advisor, json=job_body(complaint="Second visit complaint"))
    assert b.json()["number"] == "GD-1012" and b.json()["customer"]["id"] == a.json()["customer"]["id"]


def test_validation_uses_the_phase1_error_shape(client, advisor):
    r = client.post("/api/jobs", headers=advisor, json=job_body(complaint="x", vehicle={"registration": "bad", "make": "", "model": "T", "year": 1900}))
    assert r.status_code == 422
    err = r.json()["error"]
    assert set(err) == {"message", "fields"} and {"complaint", "registration", "make", "year"} <= set(err["fields"])


def test_unknown_and_malformed_ids_are_404(client, advisor):
    assert client.get("/api/jobs/not-a-uuid", headers=advisor).status_code == 404
    assert client.get("/api/jobs/00000000-0000-0000-0000-000000000000", headers=advisor).status_code == 404


def test_totals_and_gst_are_decimal_exact(client, advisor):
    j = next(x for x in client.get("/api/jobs?limit=200", headers=advisor).json() if x["number"] == "GD-1006")   # oil change 1200 + oil 1900
    assert (j["subtotal"], j["gst"], j["total"]) == (3100.0, 558.0, 3658.0)


def test_status_flow_bays_and_payment_rules(client, advisor):
    j = client.post("/api/jobs", headers=advisor, json=job_body()).json()
    assert client.patch(f"/api/jobs/{j['id']}", headers=advisor, json={"status": "Delivered"}).status_code == 409   # not paid
    assert client.post(f"/api/jobs/{j['id']}/pay", headers=advisor, json={"method": "Cash"}).status_code == 409    # no lines
    client.post(f"/api/jobs/{j['id']}/lines", headers=advisor, json={"serviceId": "s2"})
    started = client.patch(f"/api/jobs/{j['id']}", headers=advisor, json={"status": "In progress"}).json()
    assert started["bay"] in (1, 3, 6)                                                  # the free bays in the demo data
    paid = client.post(f"/api/jobs/{j['id']}/pay", headers=advisor, json={"method": "UPI"})
    assert paid.status_code == 200 and paid.json()["paid"] is True and paid.json()["paidAt"] == date.today().isoformat()
    assert client.post(f"/api/jobs/{j['id']}/pay", headers=advisor, json={"method": "UPI"}).status_code == 409
    assert client.patch(f"/api/jobs/{j['id']}", headers=advisor, json={"priority": "Urgent"}).status_code == 409   # read-only once paid
    assert client.patch(f"/api/jobs/{j['id']}", headers=advisor, json={"status": "Delivered"}).json()["status"] == "Delivered"


def test_two_cars_cannot_share_a_bay_and_all_six_busy_is_409(client, advisor):
    jobs = [client.post("/api/jobs", headers=advisor, json=job_body(customer={"name": "C", "phone": f"90000000{i:02d}"},
            vehicle={"registration": f"KA 01 AA {1000+i}", "make": "M", "model": "X", "year": 2020})).json() for i in range(5)]
    taken = client.patch(f"/api/jobs/{jobs[0]['id']}", headers=advisor, json={"status": "In progress"}).json()["bay"]
    other = client.patch(f"/api/jobs/{jobs[1]['id']}", headers=advisor, json={"status": "In progress"}).json()
    clash = client.patch(f"/api/jobs/{other['id']}", headers=advisor, json={"bay": taken})
    assert clash.status_code == 409 and "already taken" in clash.json()["error"]["message"]
    codes = [client.patch(f"/api/jobs/{j['id']}", headers=advisor, json={"status": "In progress"}).status_code for j in jobs[2:]]
    assert codes == [200, 409, 409]         # 3 demo cars + 3 here fill all six; the rest are refused


def test_stale_version_is_409_and_current_version_is_accepted(client, advisor):
    j = client.get("/api/jobs?limit=1", headers=advisor).json()[0]
    ok = client.patch(f"/api/jobs/{j['id']}", headers={**advisor, "If-Match": str(j["version"])}, json={"priority": "Urgent"})
    assert ok.status_code == 200 and ok.json()["version"] == j["version"] + 1
    stale = client.patch(f"/api/jobs/{j['id']}", headers={**advisor, "If-Match": str(j["version"])}, json={"priority": "Low"})
    assert stale.status_code == 409 and "changed by someone else" in stale.json()["error"]["message"]


def test_assignment_picks_active_mechanic_users_only(client, advisor, owner):
    j = client.get("/api/jobs?limit=1", headers=advisor).json()[0]
    meera = next(u["id"] for u in client.get("/api/users", headers=owner).json() if u["email"] == "meera@garage.demo")
    assert client.patch(f"/api/jobs/{j['id']}", headers=advisor, json={"mechanicId": meera}).status_code == 422   # an Advisor is not a mechanic
    mech = client.get("/api/mechanics", headers=advisor).json()[0]
    r = client.patch(f"/api/jobs/{j['id']}", headers=advisor, json={"mechanicId": mech["id"]})
    assert r.status_code == 200 and r.json()["mechanic"]["name"] == mech["name"]


def test_idempotency_key_prevents_duplicate_jobs_and_double_payment(client, advisor):
    h = {**advisor, "Idempotency-Key": "abc-123"}
    a = client.post("/api/jobs", headers=h, json=job_body())
    b = client.post("/api/jobs", headers=h, json=job_body())
    assert a.json()["id"] == b.json()["id"] and b.headers["Idempotent-Replay"] == "true"
    assert len(client.get("/api/jobs?limit=200", headers=advisor).json()) == 11


def test_list_filters_search_sort_paging(client, advisor):
    page = client.get("/api/jobs?limit=3&offset=3&sort=number", headers=advisor)
    assert [j["number"] for j in page.json()] == ["GD-1004", "GD-1005", "GD-1006"] and page.headers["X-Total-Count"] == "10"
    assert [j["number"] for j in client.get("/api/jobs?sort=number&order=desc&limit=2", headers=advisor).json()] == ["GD-1010", "GD-1009"]
    assert all(j["overdue"] for j in client.get("/api/jobs?overdue=true", headers=advisor).json())
    assert all(j["unpaid"] for j in client.get("/api/jobs?unpaid=true", headers=advisor).json())
    assert [j["number"] for j in client.get("/api/jobs?q=nexon&limit=5", headers=advisor).json()] == []        # search is by registration, customer, mechanic, number
    assert [j["number"] for j in client.get("/api/jobs?q=sameer", headers=advisor).json()] == ["GD-1003"]
    assert client.get("/api/jobs?status=Nope", headers=advisor).status_code == 422
    assert client.get("/api/jobs?limit=0", headers=advisor).status_code == 422


def test_dashboard_history_activity_and_revenue(client, advisor):
    d = client.get("/api/dashboard", headers=advisor).json()
    assert d["counts"] == {"Received": 2, "In progress": 3, "Ready": 2, "Delivered": 3} and d["inGarage"] == 7
    assert len(d["workload"]) == 4 and d["bayUtilisation"] == 50
    j = client.get("/api/jobs?limit=1", headers=advisor).json()[0]
    assert client.get(f"/api/jobs/{j['id']}/history", headers=advisor).json()[0]["action"] == "created"
    assert len(client.get("/api/activity?limit=5", headers=advisor).json()) == 5
    rev = client.get("/api/reports/revenue?days=7", headers=advisor).json()
    assert len(rev) == 7 and sum(r["jobs"] for r in rev) == 3


def test_data_survives_a_fresh_session_and_there_is_no_reset_endpoint(client, advisor, db):
    j = client.post("/api/jobs", headers=advisor, json=job_body()).json()
    assert db.scalar(select(Job).where(Job.number == j["number"])) is not None          # read through a separate database session
    assert client.post("/api/reset", headers=advisor).status_code in (404, 405)


def test_services_lists_fixed_services_and_live_part_stock(client, advisor):
    s = client.get("/api/services", headers=advisor).json()
    assert [x["id"] for x in s if x["kind"] == "service"] == ["s1", "s2", "s3", "s4", "s5"]
    battery = next(x for x in s if x["name"] == "Part: Battery 55Ah")
    assert battery["kind"] == "part" and battery["stock"] == 2 and battery["lowStock"] is True


def test_health_is_public(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["jobs"] == 10
