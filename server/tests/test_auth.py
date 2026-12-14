import os

os.environ["SIM_DELAY"] = "off"

from fastapi.testclient import TestClient  # noqa: E402

import store  # noqa: E402
from helpers import ADVISOR, MECHANIC, OWNER, login  # noqa: E402
from main import app  # noqa: E402

SIGNUP = {"name": "New Person", "email": "new.person@garage.demo", "password": "secret123", "role": "Advisor", "inviteCode": "GARAGE2026"}


def fresh():
    store.reset(full=True)
    return TestClient(app)


def test_signup_logs_you_in_and_never_leaks_secrets():
    c = fresh()
    r = c.post("/api/auth/signup", json=SIGNUP)
    assert r.status_code == 201 and "HttpOnly" in r.headers["set-cookie"]
    assert c.get("/api/auth/me").json()["email"] == "new.person@garage.demo"
    assert "hash" not in r.text and "salt" not in r.text and "secret123" not in r.text


def test_duplicate_email_is_409_with_a_field_message():
    c = fresh()
    c.post("/api/auth/signup", json=SIGNUP)
    r = c.post("/api/auth/signup", json=SIGNUP)
    assert r.status_code == 409 and "email" in r.json()["error"]["fields"]


def test_signup_rules():
    c = fresh()
    assert c.post("/api/auth/signup", json={**SIGNUP, "inviteCode": "nope"}).status_code == 403
    weak = c.post("/api/auth/signup", json={**SIGNUP, "password": "short"})
    assert weak.status_code == 422 and "password" in weak.json()["error"]["fields"]
    assert "password" in c.post("/api/auth/signup", json={**SIGNUP, "password": "onlyletters"}).json()["error"]["fields"]
    owner = c.post("/api/auth/signup", json={**SIGNUP, "role": "Owner"})
    assert owner.status_code == 422 and "role" in owner.json()["error"]["fields"]


def test_login_failures_do_not_reveal_which_part_was_wrong():
    c = fresh()
    wrong_pw = c.post("/api/auth/login", json={"email": ADVISOR[0], "password": "bad"})
    wrong_email = c.post("/api/auth/login", json={"email": "nobody@garage.demo", "password": "bad"})
    assert wrong_pw.status_code == wrong_email.status_code == 401
    assert wrong_pw.json() == wrong_email.json()


def test_too_many_wrong_passwords_locks_the_account_for_a_while():
    c = fresh()
    for _ in range(5):
        assert c.post("/api/auth/login", json={"email": OWNER[0], "password": "bad"}).status_code == 401
    locked = c.post("/api/auth/login", json={"email": OWNER[0], "password": OWNER[1]})
    assert locked.status_code == 429 and "Try again" in locked.json()["error"]["message"]


def test_logout_ends_the_session_for_the_cookie_and_the_token():
    c = fresh()
    token = login(c).json()["token"]
    assert c.post("/api/auth/logout").status_code == 200
    assert c.get("/api/auth/me").status_code == 401
    assert TestClient(app).get("/api/jobs", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_bearer_token_works_like_the_cookie():
    token = login(fresh()).json()["token"]
    assert TestClient(app).get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_everything_needs_a_login_except_health():
    c = fresh()
    for path in ("/api/jobs", "/api/dashboard", "/api/customers", "/api/parts", "/api/activity"):
        assert c.get(path).status_code == 401, path
    assert c.post("/api/reset").status_code == 401
    assert c.get("/api/health").status_code == 200


def test_money_screens_are_not_for_mechanics():
    mech, adv, own = fresh(), TestClient(app), TestClient(app)
    login(mech, MECHANIC); login(adv, ADVISOR); login(own, OWNER)
    assert mech.get("/api/dashboard").status_code == 403 and mech.get("/api/reports/revenue").status_code == 403
    assert adv.get("/api/dashboard").status_code == 200 and own.get("/api/dashboard").status_code == 200


def test_a_new_mechanic_can_be_assigned_jobs_by_an_advisor():
    c = fresh()
    user = c.post("/api/auth/signup", json={**SIGNUP, "role": "Mechanic"}).json()["user"]
    assert any(m["id"] == user["mechanicId"] for m in c.get("/api/mechanics").json())
    assert c.patch("/api/jobs/j1", json={"mechanicId": user["mechanicId"]}).status_code == 200  # the new mechanic may update jobs
    adv = TestClient(app)
    login(adv)
    assert adv.patch("/api/jobs/j2", json={"mechanicId": user["mechanicId"]}).status_code == 200


def test_reset_keeps_people_logged_in():
    c = fresh()
    login(c)
    assert c.post("/api/reset").status_code == 200 and c.get("/api/auth/me").status_code == 200
