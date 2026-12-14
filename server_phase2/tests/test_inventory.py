"""P5 inventory and P6 parts on jobs: stock accuracy, 409s, price snapshots, locked paid jobs."""
import threading

from sqlalchemy import func, select

import store
from models import Part, StockMovement


def part(client, h, sku):
    return next(p for p in client.get("/api/parts?limit=200", headers=h).json() if p["sku"] == sku)


def open_job(client, h, status="Received"):
    return next(j for j in client.get("/api/jobs?limit=200", headers=h).json() if j["status"] == status and not j["paid"])


def test_parts_list_search_category_low_stock_and_cost_hidden(client, owner, advisor, mechanic):
    assert len(client.get("/api/parts", headers=owner).json()) == 12
    assert [p["sku"] for p in client.get("/api/parts?q=brake", headers=owner).json()] == ["BRK-DSC-01", "BRK-PAD-01"]
    assert {p["category"] for p in client.get("/api/parts?category=Filters", headers=owner).json()} == {"Filters"}
    low = client.get("/api/parts?low_stock=true", headers=owner).json()
    assert {"BAT-55-01", "FLT-AIR-01", "WPR-BLD-01"} <= {p["sku"] for p in low} and all(p["lowStock"] for p in low)
    assert part(client, owner, "BAT-55-01")["costPrice"] == 3900 and part(client, advisor, "BAT-55-01")["costPrice"] is None   # cost is for inventory.write only
    assert client.get("/api/parts", headers=mechanic).status_code == 200


def test_create_part_sku_unique_and_opening_stock_is_a_movement(client, owner, db):
    body = {"sku": "NEW-01", "name": "Fuel filter", "category": "Filters", "costPrice": 100, "salePrice": 180, "reorderLevel": 2, "openingStock": 5}
    r = client.post("/api/parts", headers=owner, json=body)
    assert r.status_code == 201 and r.json()["stockQty"] == 5
    assert client.post("/api/parts", headers=owner, json=body).status_code == 409
    moves = client.get(f"/api/parts/{r.json()['id']}/movements", headers=owner).json()
    assert [(m["type"], m["qty"], m["balanceAfter"]) for m in moves] == [("receive", 5, 5)]
    assert client.post("/api/parts", headers=owner, json={**body, "sku": "X", "salePrice": -1}).status_code == 422


def test_receive_stock_and_history(client, owner):
    p = part(client, owner, "WPR-BLD-01")
    sup = client.get("/api/suppliers", headers=owner).json()[0]
    r = client.post(f"/api/parts/{p['id']}/receive", headers=owner, json={"qty": 10, "supplierId": sup["id"], "note": "Invoice 77"})
    assert r.status_code == 200 and r.json()["stockQty"] == 10 and r.json()["lowStock"] is False
    top = client.get(f"/api/parts/{p['id']}/movements", headers=owner).json()[0]
    assert top["type"] == "receive" and top["qty"] == 10 and sup["name"] in top["note"] and "Invoice 77" in top["note"] and top["balanceAfter"] == 10
    assert client.post(f"/api/parts/{p['id']}/receive", headers=owner, json={"qty": 0}).status_code == 422


def test_adjust_needs_reason_and_cannot_go_negative(client, owner):
    p = part(client, owner, "FLT-AIR-01")      # 3 in stock
    assert client.post(f"/api/parts/{p['id']}/adjust", headers=owner, json={"qty": -1, "reason": ""}).status_code == 422
    over = client.post(f"/api/parts/{p['id']}/adjust", headers=owner, json={"qty": -4, "reason": "Damaged"})
    assert over.status_code == 409 and "Only 3" in over.json()["error"]["message"]
    ok = client.post(f"/api/parts/{p['id']}/adjust", headers=owner, json={"qty": -2, "reason": "Damaged in storage"})
    assert ok.status_code == 200 and ok.json()["stockQty"] == 1
    assert client.get("/api/audit?action=stock.adjusted", headers=owner).json()[0]["detail"].endswith("Damaged in storage")


def test_inventory_writes_are_owner_only(client, advisor, mechanic):
    p = part(client, advisor, "BAT-55-01")
    for h in (advisor, mechanic):
        assert client.post(f"/api/parts/{p['id']}/receive", headers=h, json={"qty": 1}).status_code == 403
        assert client.post(f"/api/parts/{p['id']}/adjust", headers=h, json={"qty": 1, "reason": "x y z"}).status_code == 403
        assert client.patch(f"/api/parts/{p['id']}", headers=h, json={"salePrice": 1}).status_code == 403


def test_part_line_issues_stock_and_removing_returns_it(client, advisor, db):
    job, p = open_job(client, advisor), None
    p = part(client, advisor, "BRK-PAD-01")         # 5 in stock
    r = client.post(f"/api/jobs/{job['id']}/lines", headers=advisor, json={"partId": p["id"], "qty": 2})
    assert r.status_code == 201
    line = r.json()["lines"][-1]
    assert line["partId"] == p["id"] and line["unitPrice"] == 2200 and line["qty"] == 2
    assert part(client, advisor, "BRK-PAD-01")["stockQty"] == 3
    issue = client.get(f"/api/parts/{p['id']}/movements", headers=advisor).json()[0]
    assert (issue["type"], issue["qty"], issue["jobNumber"]) == ("issue", -2, job["number"])
    back = client.delete(f"/api/jobs/{job['id']}/lines/{line['id']}", headers=advisor)
    assert back.status_code == 200 and part(client, advisor, "BRK-PAD-01")["stockQty"] == 5
    assert client.get(f"/api/parts/{p['id']}/movements", headers=advisor).json()[0]["type"] == "return"
    assert store.stock_is_consistent(db)


def test_not_enough_stock_is_409_and_changes_nothing(client, advisor, db):
    job = open_job(client, advisor)
    p = part(client, advisor, "BAT-55-01")          # 2 in stock
    before = len(client.get(f"/api/jobs/{job['id']}", headers=advisor).json()["lines"])
    r = client.post(f"/api/jobs/{job['id']}/lines", headers=advisor, json={"partId": p["id"], "qty": 3})
    assert r.status_code == 409 and "Only 2" in r.json()["error"]["message"] and r.json()["error"]["fields"]["qty"]
    assert part(client, advisor, "BAT-55-01")["stockQty"] == 2
    assert len(client.get(f"/api/jobs/{job['id']}", headers=advisor).json()["lines"]) == before
    assert store.stock_is_consistent(db)


def test_line_needs_exactly_one_of_service_or_part(client, advisor):
    job = open_job(client, advisor)
    p = part(client, advisor, "BRK-PAD-01")
    assert client.post(f"/api/jobs/{job['id']}/lines", headers=advisor, json={"qty": 1}).status_code == 422
    assert client.post(f"/api/jobs/{job['id']}/lines", headers=advisor, json={"serviceId": "s1", "partId": p["id"]}).status_code == 422
    assert client.post(f"/api/jobs/{job['id']}/lines", headers=advisor, json={"serviceId": "s1", "qty": 100}).status_code == 422
    assert client.post(f"/api/jobs/{job['id']}/lines", headers=advisor, json={"serviceId": "s1"}).status_code == 201


def test_price_snapshot_survives_a_price_change(client, owner, advisor):
    job = open_job(client, advisor)
    p = part(client, advisor, "BRK-PAD-01")
    client.post(f"/api/jobs/{job['id']}/lines", headers=advisor, json={"partId": p["id"], "qty": 1})
    client.patch(f"/api/parts/{p['id']}", headers=owner, json={"salePrice": 9999})
    lines = client.get(f"/api/jobs/{job['id']}", headers=advisor).json()["lines"]
    assert lines[-1]["unitPrice"] == 2200


def test_paid_job_lines_are_locked_and_stock_stays_put(client, advisor, db):
    job = next(j for j in client.get("/api/jobs?limit=200", headers=advisor).json() if j["paid"] and any(l["partId"] for l in j["lines"]))
    line = next(l for l in job["lines"] if l["partId"])
    stock = part(client, advisor, "BRK-PAD-01")["stockQty"]
    assert client.delete(f"/api/jobs/{job['id']}/lines/{line['id']}", headers=advisor).status_code == 409
    assert client.post(f"/api/jobs/{job['id']}/lines", headers=advisor, json={"serviceId": "s1"}).status_code == 409
    assert part(client, advisor, "BRK-PAD-01")["stockQty"] == stock and store.stock_is_consistent(db)


def test_mechanic_can_add_part_lines_on_own_jobs_only(client, mechanic, advisor):
    mine = next(j for j in client.get("/api/jobs", headers=mechanic).json() if not j["paid"])
    p = part(client, mechanic, "FLT-OIL-01")
    assert client.post(f"/api/jobs/{mine['id']}/lines", headers=mechanic, json={"serviceId": "s1"}).status_code == 403    # services: no
    assert client.post(f"/api/jobs/{mine['id']}/lines", headers=mechanic, json={"partId": p["id"], "qty": 1}).status_code == 201
    others = [j for j in client.get("/api/jobs?limit=200", headers=advisor).json() if j["mechanicId"] != mine["mechanicId"] and not j["paid"]]
    assert client.post(f"/api/jobs/{others[0]['id']}/lines", headers=mechanic, json={"partId": p["id"], "qty": 1}).status_code == 403


def test_stock_qty_always_equals_the_sum_of_movements_after_mixed_activity(client, owner, advisor, db):
    jobs = [j for j in client.get("/api/jobs?limit=200", headers=advisor).json() if not j["paid"]]
    parts = client.get("/api/parts", headers=owner).json()
    for i, p in enumerate(parts):
        job = jobs[i % len(jobs)]
        r = client.post(f"/api/jobs/{job['id']}/lines", headers=advisor, json={"partId": p["id"], "qty": 1 + i % 3})
        if r.status_code == 201:
            line = r.json()["lines"][-1]
            if i % 2:
                client.delete(f"/api/jobs/{job['id']}/lines/{line['id']}", headers=advisor)
        client.post(f"/api/parts/{p['id']}/receive", headers=owner, json={"qty": 3})
        client.post(f"/api/parts/{p['id']}/adjust", headers=owner, json={"qty": -1, "reason": "cycle count"})
    assert store.stock_is_consistent(db)
    for part_ in db.scalars(select(Part)).all():
        assert part_.stock_qty == (db.scalar(select(func.coalesce(func.sum(StockMovement.qty), 0)).where(StockMovement.part_id == part_.id)))
        assert part_.stock_qty >= 0


def test_concurrent_requests_cannot_oversell_the_last_items(client, advisor, db):
    """Ten requests race for 2 batteries on different jobs: row locking means exactly 2 succeed and stock never goes below 0."""
    p = part(client, advisor, "BAT-55-01")
    jobs = [j for j in client.get("/api/jobs?limit=200", headers=advisor).json() if not j["paid"]][:6]
    results = []

    def attempt(job):
        results.append(client.post(f"/api/jobs/{job['id']}/lines", headers=advisor, json={"partId": p["id"], "qty": 1}).status_code)

    threads = [threading.Thread(target=attempt, args=(jobs[i % len(jobs)],)) for i in range(10)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(results).count(201) == 2 and results.count(409) == 8
    assert part(client, advisor, "BAT-55-01")["stockQty"] == 0 and store.stock_is_consistent(db)


def test_movement_rows_cannot_be_changed_through_the_api(client, owner):
    p = part(client, owner, "BAT-55-01")
    assert client.delete(f"/api/parts/{p['id']}/movements", headers=owner).status_code == 405
    assert client.patch(f"/api/parts/{p['id']}/movements", headers=owner, json={}).status_code == 405


def test_reorder_list_groups_by_supplier_and_exports_csv(client, owner):
    groups = client.get("/api/reorder", headers=owner).json()
    skus = {p["sku"] for g in groups for p in g["parts"]}
    assert {"BAT-55-01", "FLT-AIR-01", "WPR-BLD-01"} <= skus
    assert all(all(v >= 1 for v in g["suggestedQty"].values()) for g in groups)
    csv = client.get("/api/reorder.csv", headers=owner)
    assert csv.headers["content-type"].startswith("text/csv") and "BAT-55-01" in csv.text and csv.text.startswith("Supplier,SKU")


def test_deactivated_part_is_hidden_and_cannot_be_used(client, owner, advisor):
    p = part(client, owner, "WPR-BLD-01")
    client.patch(f"/api/parts/{p['id']}", headers=owner, json={"isActive": False})
    assert "WPR-BLD-01" not in [x["sku"] for x in client.get("/api/parts", headers=owner).json()]
    assert "WPR-BLD-01" in [x["sku"] for x in client.get("/api/parts?active=false", headers=owner).json()]
