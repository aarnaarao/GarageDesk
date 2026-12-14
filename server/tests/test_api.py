import os

os.environ["SIM_DELAY"] = "off"

from datetime import date, timedelta  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

import store  # noqa: E402
from helpers import ensure  # noqa: E402
from main import app  # noqa: E402

client = TestClient(app)


def setup_function():
    store.reset()
    ensure(client)


def new_job(reg="KA 09 ZZ 1111", phone="9000000000", **over):
    body = {"customer": {"name": "Test User", "phone": phone},
            "vehicle": {"registration": reg, "make": "Tata", "model": "Tiago", "year": 2020},
            "complaint": "Brake noise", "priority": "Normal", "promisedDate": (date.today() + timedelta(days=2)).isoformat()}
    body.update(over)
    return client.post("/api/jobs", json=body)


def test_list_includes_server_side_totals():
    job = next(j for j in client.get("/api/jobs").json() if j["id"] == "j6")
    assert (job["subtotal"], job["gst"], job["total"]) == (3100, 558, 3658)
    assert job["unpaid"] is True


def test_create_returns_201_and_reuses_vehicle():
    assert new_job().status_code == 201
    before = sum(len(c["vehicles"]) for c in client.get("/api/customers").json())
    assert new_job().status_code == 201
    assert sum(len(c["vehicles"]) for c in client.get("/api/customers").json()) == before


def test_validation_errors_use_the_error_shape():
    r = new_job(reg="BAD", phone="123")
    assert r.status_code == 422
    fields = r.json()["error"]["fields"]
    assert "registration" in fields and "phone" in fields


def test_past_promised_date_is_rejected():
    r = new_job(promisedDate=(date.today() - timedelta(days=1)).isoformat())
    assert r.status_code == 422 and "promisedDate" in r.json()["error"]["fields"]


def test_unknown_job_is_404():
    r = client.get("/api/jobs/nope")
    assert r.status_code == 404 and r.json()["error"]["message"]


def test_adding_a_line_updates_totals():
    r = client.post("/api/jobs/j1/lines", json={"serviceId": "s1", "qty": 2})
    assert r.status_code == 201
    j = r.json()
    assert (j["subtotal"], j["gst"], j["total"]) == (5000, 900, 5900)


def test_cannot_hand_over_before_payment():
    r = client.patch("/api/jobs/j6", json={"status": "Delivered"})
    assert r.status_code == 409


def test_pay_then_deliver_and_double_pay_is_refused():
    assert client.post("/api/jobs/j6/pay", json={"method": "UPI"}).status_code == 200
    assert client.patch("/api/jobs/j6", json={"status": "Delivered"}).status_code == 200
    assert client.post("/api/jobs/j6/pay", json={"method": "Cash"}).status_code == 409


def test_paid_jobs_are_read_only():
    client.post("/api/jobs/j6/pay", json={"method": "Card"})
    assert client.post("/api/jobs/j6/lines", json={"serviceId": "s1", "qty": 1}).status_code == 409
    assert client.patch("/api/jobs/j6", json={"priority": "Urgent"}).status_code == 409


def test_bay_cannot_be_double_booked():
    assert client.patch("/api/jobs/j4", json={"bay": 2}).status_code == 409


def test_start_work_assigns_a_bay_and_runs_out():
    assert client.patch("/api/jobs/j1", json={"status": "In progress"}).json()["bay"] == 1
    assert client.patch("/api/jobs/j2", json={"status": "In progress"}).json()["bay"] == 3
    third = new_job().json()["id"]
    assert client.patch(f"/api/jobs/{third}", json={"status": "In progress"}).json()["bay"] == 6
    fourth = new_job(reg="KA 09 ZZ 2222", phone="9000000001").json()["id"]
    assert client.patch(f"/api/jobs/{fourth}", json={"status": "In progress"}).status_code == 409


def test_dashboard_numbers_come_from_the_server():
    d = client.get("/api/dashboard").json()
    assert d["counts"]["In progress"] == 3 and d["inGarage"] == 7 and d["outstanding"] > 0


def test_reset_restores_the_seed():
    client.post("/api/jobs/j6/pay", json={"method": "UPI"})
    assert client.post("/api/reset").status_code == 200
    assert client.get("/api/jobs/j6").json()["paid"] is False
