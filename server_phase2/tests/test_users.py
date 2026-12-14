"""P3 user management, P10 password change, P8 audit."""
from conftest import login


def users(client, owner, **params):
    return client.get("/api/users", headers=owner, params=params)


def new_user(**over):
    return {"name": "Kiran Patel", "email": "kiran@garage.demo", "role": "Mechanic", "password": "temp12345", **over}


def test_list_search_filter_and_paging(client, owner):
    assert len(users(client, owner).json()) == 6
    assert {u["role"] for u in users(client, owner, role="Mechanic").json()} == {"Mechanic"}
    assert [u["email"] for u in users(client, owner, q="meera").json()] == ["meera@garage.demo"]
    r = users(client, owner, limit=2, offset=2)
    assert len(r.json()) == 2 and r.headers["X-Total-Count"] == "6"
    assert users(client, owner, q="%").json() == []            # a wildcard is searched literally, not as a pattern
    assert all("password" not in u and "hash" not in str(u).lower() for u in users(client, owner).json())


def test_create_user_and_login_with_it(client, owner):
    r = client.post("/api/users", headers=owner, json=new_user(mustChangePassword=False))
    assert r.status_code == 201 and r.json()["role"] == "Mechanic" and r.json()["isActive"] is True
    assert login(client, "kiran@garage.demo", "temp12345")
    assert "Kiran Patel" in [m["name"] for m in client.get("/api/mechanics", headers=owner).json()]   # P7: mechanics are users


def test_email_must_be_unique_and_valid(client, owner):
    assert client.post("/api/users", headers=owner, json=new_user(email="ravi@garage.demo")).status_code == 409
    assert client.post("/api/users", headers=owner, json=new_user(email="RAVI@garage.demo")).status_code == 409   # case-insensitive
    r = client.post("/api/users", headers=owner, json=new_user(email="not-an-email", password="short"))
    assert r.status_code == 422 and {"email", "password"} <= set(r.json()["error"]["fields"])


def test_edit_name_role_and_audit_trail(client, owner):
    uid = next(u["id"] for u in users(client, owner).json() if u["email"] == "farhan@garage.demo")
    r = client.patch(f"/api/users/{uid}", headers=owner, json={"name": "Farhan A.", "role": "Advisor"})
    assert r.status_code == 200 and r.json()["name"] == "Farhan A." and r.json()["role"] == "Advisor"
    entries = client.get("/api/audit?action=user.updated", headers=owner).json()
    assert entries and "role Mechanic → Advisor" in entries[0]["detail"] and entries[0]["user"] == "Ravi Menon"


def test_nobody_can_deactivate_themselves(client, owner):
    me = client.get("/api/auth/me", headers=owner).json()["id"]
    r = client.patch(f"/api/users/{me}", headers=owner, json={"isActive": False})
    assert r.status_code == 409 and "own account" in r.json()["error"]["message"]


def test_last_active_owner_is_protected(client, owner):
    # make a second owner, then have them try to remove the first, and the first try to remove the second
    second = client.post("/api/users", headers=owner, json=new_user(role="Owner", email="second@garage.demo", mustChangePassword=False)).json()
    first_id = client.get("/api/auth/me", headers=owner).json()["id"]
    second_h = login(client, "second@garage.demo", "temp12345")
    assert client.patch(f"/api/users/{first_id}", headers=second_h, json={"isActive": False}).status_code == 200   # two owners: fine
    # now only `second` is active. They cannot demote or deactivate themselves (the last Owner)
    assert client.patch(f"/api/users/{second['id']}", headers=second_h, json={"role": "Advisor"}).status_code == 409
    assert client.patch(f"/api/users/{second['id']}", headers=second_h, json={"isActive": False}).status_code == 409
    # reactivating the first owner is allowed, and works
    assert client.patch(f"/api/users/{first_id}", headers=second_h, json={"isActive": True}).status_code == 200


def test_cannot_demote_the_only_owner(client, owner):
    me = client.get("/api/auth/me", headers=owner).json()["id"]
    r = client.patch(f"/api/users/{me}", headers=owner, json={"role": "Advisor"})
    assert r.status_code == 409 and "Owner" in r.json()["error"]["message"]


def test_there_is_no_hard_delete(client, owner):
    uid = next(u["id"] for u in users(client, owner).json() if u["email"] == "farhan@garage.demo")
    assert client.delete(f"/api/users/{uid}", headers=owner).status_code == 405


def test_reset_password_and_forced_change(client, owner):
    uid = next(u["id"] for u in users(client, owner).json() if u["email"] == "imran@garage.demo")
    r = client.post(f"/api/users/{uid}/reset-password", headers=owner, json={"password": "fresh-pass-1", "mustChangePassword": True})
    assert r.status_code == 200 and r.json()["mustChangePassword"] is True
    assert client.post("/api/auth/login", json={"email": "imran@garage.demo", "password": "mechanic123"}).status_code == 401   # old password dead
    h = login(client, "imran@garage.demo", "fresh-pass-1")
    assert client.get("/api/auth/me", headers=h).json()["mustChangePassword"] is True
    blocked = client.get("/api/jobs", headers=h)                                  # forced reset is enforced on the server, not just the UI
    assert blocked.status_code == 403 and "temporary password" in blocked.json()["error"]["message"]
    bad = client.post("/api/auth/change-password", headers=h, json={"currentPassword": "nope", "newPassword": "brand-new-9"})
    assert bad.status_code == 422 and "currentPassword" in bad.json()["error"]["fields"]
    assert client.post("/api/auth/change-password", headers=h, json={"currentPassword": "fresh-pass-1", "newPassword": "brand-new-9"}).status_code == 200
    assert client.get("/api/jobs", headers=h).status_code == 200


def test_audit_log_records_logins_and_is_owner_only_and_filterable(client, owner, advisor):
    client.post("/api/auth/login", json={"email": "ravi@garage.demo", "password": "wrong-pass-1"})
    rows = client.get("/api/audit?action=login", headers=owner).json()
    actions = {r["action"] for r in rows}
    assert {"login.success", "login.failed"} <= actions
    assert client.get("/api/audit", headers=advisor).status_code == 403
    r = client.get("/api/audit?limit=1&entity=session", headers=owner)
    assert len(r.json()) == 1 and int(r.headers["X-Total-Count"]) >= 3
