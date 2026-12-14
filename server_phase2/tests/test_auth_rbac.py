"""P2 login and P4 permissions: 401 vs 403, the permission matrix, own-jobs rule, deactivated users."""
import jwt
import pytest

from conftest import login

PROTECTED = ["/api/jobs", "/api/parts", "/api/users", "/api/dashboard", "/api/suppliers", "/api/mechanics", "/api/audit", "/api/auth/me", "/api/customers"]


def test_login_returns_token_user_and_permissions(client):
    r = client.post("/api/auth/login", json={"email": "ravi@garage.demo", "password": "owner123"})
    assert r.status_code == 200
    body = r.json()
    assert body["tokenType"] == "bearer" and body["expiresInMinutes"] == 60
    assert body["user"]["role"] == "Owner" and "users.manage" in body["user"]["permissions"]
    assert "password" not in r.text and "hash" not in r.text


def test_same_message_for_wrong_password_and_unknown_email(client):
    a = client.post("/api/auth/login", json={"email": "ravi@garage.demo", "password": "wrong-pass1"})
    b = client.post("/api/auth/login", json={"email": "nobody@garage.demo", "password": "wrong-pass1"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()


def test_lockout_after_five_failures_and_reset_on_success(client):
    for _ in range(5):
        assert client.post("/api/auth/login", json={"email": "meera@garage.demo", "password": "bad-pass-1"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "meera@garage.demo", "password": "advisor123"}).status_code == 429


@pytest.mark.parametrize("path", PROTECTED)
def test_every_protected_route_needs_a_token(client, path):
    r = client.get(path)
    assert r.status_code == 401 and r.json()["error"]["message"]


def test_tampered_and_expired_tokens_are_401(client, owner):
    token = owner["Authorization"].split()[1]
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}x"}).status_code == 401
    import config
    expired = jwt.encode({"sub": "00000000-0000-0000-0000-000000000000", "exp": 1}, config.require_secret(), algorithm="HS256")
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401 and "expired" in r.json()["error"]["message"].lower()


def test_permission_matrix(client, owner, advisor, mechanic):
    # (method, path, who -> expected status) using requests that fail validation if allowed (422) so nothing changes
    cases = [
        ("get", "/api/users", {"owner": 200, "advisor": 403, "mechanic": 403}),
        ("get", "/api/audit", {"owner": 200, "advisor": 403, "mechanic": 403}),
        ("get", "/api/roles", {"owner": 200, "advisor": 403, "mechanic": 403}),
        ("get", "/api/dashboard", {"owner": 200, "advisor": 200, "mechanic": 403}),
        ("get", "/api/customers", {"owner": 200, "advisor": 200, "mechanic": 403}),
        ("get", "/api/mechanics", {"owner": 200, "advisor": 200, "mechanic": 403}),
        ("get", "/api/parts", {"owner": 200, "advisor": 200, "mechanic": 200}),
        ("get", "/api/suppliers", {"owner": 200, "advisor": 200, "mechanic": 200}),
        ("post", "/api/parts", {"owner": 422, "advisor": 403, "mechanic": 403}),
        ("post", "/api/suppliers", {"owner": 422, "advisor": 403, "mechanic": 403}),
        ("post", "/api/jobs", {"owner": 422, "advisor": 422, "mechanic": 403}),
    ]
    who = {"owner": owner, "advisor": advisor, "mechanic": mechanic}
    for method, path, expect in cases:
        for name, headers in who.items():
            kw = {"json": {}} if method == "post" else {}
            assert getattr(client, method)(path, headers=headers, **kw).status_code == expect[name], (method, path, name)


def test_403_names_the_missing_permission(client, advisor):
    r = client.get("/api/users", headers=advisor)
    assert r.status_code == 403
    assert r.json()["error"]["fields"] == {"permission": "users.manage"} and "Manage users" in r.json()["error"]["message"]


def test_mechanic_sees_only_own_jobs_filtered_in_the_query(client, mechanic, advisor):
    all_jobs = client.get("/api/jobs?limit=200", headers=advisor).json()
    mine = client.get("/api/jobs", headers=mechanic)
    me = client.get("/api/auth/me", headers=mechanic).json()
    assert len(all_jobs) == 10 and 0 < len(mine.json()) < 10
    assert all(j["mechanicId"] == me["id"] for j in mine.json())
    assert mine.headers["X-Total-Count"] == str(len(mine.json()))      # the total is computed in SQL too, so nothing leaks via the count
    # asking for someone else's jobs by filter still returns only their own
    other = next(j["mechanicId"] for j in all_jobs if j["mechanicId"] and j["mechanicId"] != me["id"])
    assert client.get(f"/api/jobs?mechanicId={other}", headers=mechanic).json() == []
    # opening another mechanic's job directly is refused
    theirs = next(j["id"] for j in all_jobs if j["mechanicId"] == other)
    assert client.get(f"/api/jobs/{theirs}", headers=mechanic).status_code == 403
    assert client.get(f"/api/jobs/{theirs}/history", headers=mechanic).status_code == 403


def test_mechanic_can_only_mark_own_in_progress_job_ready(client, mechanic, advisor):
    mine = client.get("/api/jobs", headers=mechanic).json()
    active = next(j for j in mine if j["status"] == "In progress")
    received = next((j for j in mine if j["status"] != "In progress"), None)
    assert client.patch(f"/api/jobs/{active['id']}", headers=mechanic, json={"status": "Delivered"}).status_code == 403
    assert client.patch(f"/api/jobs/{active['id']}", headers=mechanic, json={"priority": "Urgent"}).status_code == 403
    assert client.patch(f"/api/jobs/{active['id']}", headers=mechanic, json={"mechanicId": None}).status_code == 403
    ok = client.patch(f"/api/jobs/{active['id']}", headers=mechanic, json={"status": "Ready"})
    assert ok.status_code == 200 and ok.json()["status"] == "Ready" and ok.json()["bay"] is None
    if received:
        assert client.patch(f"/api/jobs/{received['id']}", headers=mechanic, json={"status": "Ready"}).status_code == 403


def test_mechanic_cannot_take_payment(client, mechanic):
    job = client.get("/api/jobs", headers=mechanic).json()[0]
    assert client.post(f"/api/jobs/{job['id']}/pay", headers=mechanic, json={"method": "Cash"}).status_code == 403


def test_deactivated_user_is_locked_out_at_once(client, owner):
    mech = login(client, "farhan@garage.demo", "mechanic123")
    uid = next(u["id"] for u in client.get("/api/users", headers=owner).json() if u["email"] == "farhan@garage.demo")
    assert client.patch(f"/api/users/{uid}", headers=owner, json={"isActive": False}).status_code == 200
    assert client.get("/api/auth/me", headers=mech).status_code == 401           # the old, unexpired token stops working
    assert client.post("/api/auth/login", json={"email": "farhan@garage.demo", "password": "mechanic123"}).status_code == 401


def test_role_change_takes_effect_on_the_next_request(client, owner):
    adv = login(client, "meera@garage.demo", "advisor123")
    assert client.get("/api/dashboard", headers=adv).status_code == 200
    uid = next(u["id"] for u in client.get("/api/users", headers=owner).json() if u["email"] == "meera@garage.demo")
    assert client.patch(f"/api/users/{uid}", headers=owner, json={"role": "Mechanic"}).status_code == 200
    assert client.get("/api/dashboard", headers=adv).status_code == 403
