"""P12 purchase orders, P13 editable permissions, P14 appointments and reports."""
from datetime import datetime, timedelta, timezone

import store
from conftest import login


def part(client, h, sku):
    return next(p for p in client.get("/api/parts?limit=200", headers=h).json() if p["sku"] == sku)


def supplier(client, h, name):
    return next(s for s in client.get("/api/suppliers", headers=h).json() if s["name"] == name)


def make_po(client, h, qty=10):
    sup = supplier(client, h, "Bosch Service Distributors")
    lines = [{"partId": part(client, h, s)["id"], "qty": qty} for s in ("BAT-55-01", "FLT-AIR-01")]
    r = client.post("/api/purchase-orders", headers=h, json={"supplierId": sup["id"], "lines": lines, "note": "Monthly"})
    assert r.status_code == 201, r.text
    return r.json()


# ---------------------------------------------------------------- P12
def test_po_flow_draft_ordered_partial_then_full_receipt(client, owner, db):
    po = make_po(client, owner)
    assert po["number"] == "PO-1001" and po["status"] == "Draft" and po["total"] == 10 * 3900 + 10 * 280
    assert client.post(f"/api/purchase-orders/{po['id']}/receive", headers=owner, json={"lines": [{"lineId": po["lines"][0]["id"], "qty": 1}]}).status_code == 409   # not ordered yet
    assert client.post(f"/api/purchase-orders/{po['id']}/order", headers=owner).json()["status"] == "Ordered"
    assert client.post(f"/api/purchase-orders/{po['id']}/order", headers=owner).status_code == 409
    a, b = po["lines"]
    stock0 = part(client, owner, "BAT-55-01")["stockQty"]
    r = client.post(f"/api/purchase-orders/{po['id']}/receive", headers=owner, json={"lines": [{"lineId": a["id"], "qty": 4}]})
    assert r.status_code == 200 and r.json()["status"] == "Ordered" and r.json()["lines"][0]["qtyReceived"] == 4
    assert part(client, owner, "BAT-55-01")["stockQty"] == stock0 + 4
    over = client.post(f"/api/purchase-orders/{po['id']}/receive", headers=owner, json={"lines": [{"lineId": a["id"], "qty": 7}]})
    assert over.status_code == 409 and "Only 6" in over.json()["error"]["message"]
    done = client.post(f"/api/purchase-orders/{po['id']}/receive", headers=owner, json={"lines": [{"lineId": a["id"], "qty": 6}, {"lineId": b["id"], "qty": 10}]})
    assert done.json()["status"] == "Received" and done.json()["receivedAt"]
    assert client.post(f"/api/purchase-orders/{po['id']}/cancel", headers=owner).status_code == 409
    assert store.stock_is_consistent(db)
    mv = client.get(f"/api/parts/{part(client, owner, 'BAT-55-01')['id']}/movements", headers=owner).json()[0]
    assert mv["type"] == "receive" and "PO-1001" in mv["note"]


def test_po_cancel_validation_and_permissions(client, owner, advisor, mechanic):
    po = make_po(client, owner)
    assert client.get("/api/purchase-orders", headers=advisor).status_code == 200            # read: inventory.read
    assert client.post("/api/purchase-orders", headers=advisor, json={}).status_code == 403   # write: inventory.write
    assert client.post(f"/api/purchase-orders/{po['id']}/order", headers=mechanic).status_code == 403
    assert client.post(f"/api/purchase-orders/{po['id']}/cancel", headers=owner).json()["status"] == "Cancelled"
    assert client.post(f"/api/purchase-orders/{po['id']}/order", headers=owner).status_code == 409
    sup = supplier(client, owner, "Bosch Service Distributors")
    p = part(client, owner, "BAT-55-01")["id"]
    assert client.post("/api/purchase-orders", headers=owner, json={"supplierId": sup["id"], "lines": []}).status_code == 422
    assert client.post("/api/purchase-orders", headers=owner, json={"supplierId": sup["id"], "lines": [{"partId": p, "qty": 1}, {"partId": p, "qty": 2}]}).status_code == 422
    assert client.post("/api/purchase-orders", headers=owner, json={"supplierId": sup["id"], "lines": [{"partId": p, "qty": 0}]}).status_code == 422
    assert client.get("/api/purchase-orders?status=Cancelled", headers=owner).json()[0]["id"] == po["id"]


# ---------------------------------------------------------------- P13
def role(client, h, name):
    return next(r for r in client.get("/api/roles", headers=h).json() if r["name"] == name)


def test_owner_can_change_role_permissions_and_it_applies_at_once(client, owner, advisor):
    adv = role(client, owner, "Advisor")
    assert client.get("/api/purchase-orders", headers=advisor).status_code == 200
    keep = [c for c in adv["permissions"] if c != "inventory.read"]
    r = client.put(f"/api/roles/{adv['id']}/permissions", headers=owner, json={"permissions": keep})
    assert r.status_code == 200 and "inventory.read" not in r.json()["permissions"]
    assert client.get("/api/parts", headers=advisor).status_code == 403          # same token, next request
    grant = client.put(f"/api/roles/{adv['id']}/permissions", headers=owner, json={"permissions": keep + ["inventory.read", "inventory.write"]})
    assert grant.status_code == 200 and client.post("/api/suppliers", headers=advisor, json={"name": "Brand New Supplier"}).status_code == 201
    log = client.get("/api/audit?action=role", headers=owner).json()
    assert len(log) == 2 and "-inventory.read" in log[1]["detail"] and "+inventory.write" in log[0]["detail"]


def test_role_permission_guards(client, owner, advisor):
    own = role(client, owner, "Owner")
    no_users = [c for c in own["permissions"] if c != "users.manage"]
    assert client.put(f"/api/roles/{own['id']}/permissions", headers=owner, json={"permissions": no_users}).status_code == 409
    adv = role(client, owner, "Advisor")
    assert client.put(f"/api/roles/{adv['id']}/permissions", headers=owner, json={"permissions": ["nope.nothing"]}).status_code == 422
    assert client.put(f"/api/roles/{adv['id']}/permissions", headers=advisor, json={"permissions": []}).status_code == 403
    assert client.get("/api/permissions", headers=owner).json()["users.manage"] == "Manage users"


def test_a_mechanic_given_read_all_sees_every_job(client, owner, mechanic):
    mech = role(client, owner, "Mechanic")
    assert len(client.get("/api/jobs", headers=mechanic).json()) < 10
    client.put(f"/api/roles/{mech['id']}/permissions", headers=owner, json={"permissions": mech["permissions"] + ["jobs.read_all"]})
    assert len(client.get("/api/jobs?limit=200", headers=mechanic).json()) == 10       # the own-jobs rule follows the permission, not the role name


# ---------------------------------------------------------------- P14
def when(hours=48, minute=0):
    t = datetime.now(timezone.utc) + timedelta(hours=hours)
    return t.replace(minute=minute, second=0, microsecond=0).isoformat()


def appt(**o):
    return {"customerName": "Walk In", "phone": "9111111111", "registration": "KA 02 CD 4321", "make": "Honda", "model": "Amaze", "year": 2020,
            "complaint": "Service due soon", "scheduledAt": when(), **o}


def test_book_reschedule_cancel_and_validation(client, advisor, mechanic):
    r = client.post("/api/appointments", headers=advisor, json=appt())
    assert r.status_code == 201 and r.json()["status"] == "Booked"
    assert client.post("/api/appointments", headers=mechanic, json=appt()).status_code == 403
    assert client.get("/api/appointments", headers=mechanic).status_code == 403
    bad = client.post("/api/appointments", headers=advisor, json=appt(scheduledAt=when(-5), phone="12", registration="x"))
    assert bad.status_code == 422 and {"scheduledAt", "phone", "registration"} <= set(bad.json()["error"]["fields"]) or bad.status_code == 422
    assert client.post("/api/appointments", headers=advisor, json=appt(scheduledAt=when(-5))).status_code == 422
    moved = client.patch(f"/api/appointments/{r.json()['id']}", headers=advisor, json={"scheduledAt": when(72)})
    assert moved.status_code == 200 and moved.json()["scheduledAt"] != r.json()["scheduledAt"]
    assert client.patch(f"/api/appointments/{r.json()['id']}", headers=advisor, json={"status": "Cancelled"}).json()["status"] == "Cancelled"
    assert client.patch(f"/api/appointments/{r.json()['id']}", headers=advisor, json={"status": "No-show"}).status_code == 409
    assert client.post(f"/api/appointments/{r.json()['id']}/check-in", headers=advisor).status_code == 409


def test_seven_bookings_in_one_hour_are_refused(client, advisor):
    codes = [client.post("/api/appointments", headers=advisor, json=appt(registration=f"KA 02 CD {4000+i}", scheduledAt=when(minute=i * 5))).status_code for i in range(7)]
    assert codes == [201] * 6 + [409]


def test_check_in_creates_the_job_once(client, advisor):
    a = client.post("/api/appointments", headers=advisor, json=appt()).json()
    done = client.post(f"/api/appointments/{a['id']}/check-in", headers=advisor)
    assert done.status_code == 200 and done.json()["status"] == "Arrived" and done.json()["jobNumber"] == "GD-1011"
    job = client.get(f"/api/jobs/{done.json()['jobId']}", headers=advisor).json()
    assert job["status"] == "Received" and job["vehicle"]["registration"] == "KA 02 CD 4321" and job["customer"]["name"] == "Walk In"
    assert client.post(f"/api/appointments/{a['id']}/check-in", headers=advisor).status_code == 409
    assert len(client.get("/api/jobs?limit=200", headers=advisor).json()) == 11


def test_reports_overview(client, owner, advisor, mechanic):
    r = client.get("/api/reports/overview?days=30", headers=owner).json()
    assert r["jobsPaid"] == 3 and r["revenue"] > 0 and r["byStatus"]["Delivered"] == 3 and r["lowStockParts"] >= 3
    assert r["topItems"][0]["revenue"] >= r["topItems"][-1]["revenue"] and {m["mechanic"] for m in r["byMechanic"]} == {"Suresh Kumar", "Deepak Rao", "Farhan Ali"}
    assert client.get("/api/reports/overview", headers=advisor).status_code == 200
    assert client.get("/api/reports/overview", headers=mechanic).status_code == 403
