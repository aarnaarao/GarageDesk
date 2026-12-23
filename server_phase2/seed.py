"""Development seed command. Run from the server_phase2 folder:

    python seed.py            # add roles/permissions, and demo data if the database is empty
    python seed.py --reset    # wipe every table first, then load the demo data (development only)

There is deliberately no HTTP endpoint for this: a running app cannot be wiped by a request.
"""
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.orm import Session

import permissions as perm
import security
import store
from database import SessionLocal
from models import Customer, Job, JobEvent, JobLine, Part, Permission, Role, RolePermission, Supplier, User, Vehicle

DEMO_USERS = [  # name, email, password, role
    ("Ravi Menon", "ravi@garage.demo", "owner123", "Owner"),
    ("Meera Rao", "meera@garage.demo", "advisor123", "Advisor"),
    ("Imran Sheikh", "imran@garage.demo", "mechanic123", "Mechanic"),
    ("Suresh Kumar", "suresh@garage.demo", "mechanic123", "Mechanic"),
    ("Deepak Rao", "deepak@garage.demo", "mechanic123", "Mechanic"),
    ("Farhan Ali", "farhan@garage.demo", "mechanic123", "Mechanic"),
]
SUPPLIERS = [("AutoZone Parts Pvt Ltd", "08022334455", "orders@autozone.demo"), ("Bosch Service Distributors", "08044556677", "sales@boschdist.demo"),
             ("Castrol Wholesale", "08077889900", "trade@castrol.demo")]
# sku, name, category, unit, cost, sale, final stock wanted, reorder level, supplier index
PARTS = [
    ("BRK-PAD-01", "Brake pads (set)", "Brakes", "set", 1500, 2200, 5, 3, 0), ("BRK-DSC-01", "Brake disc", "Brakes", "pcs", 1800, 2600, 8, 3, 0),
    ("OIL-4L-01", "Engine oil 4L", "Fluids", "can", 1300, 1900, 7, 4, 2), ("CLT-1L-01", "Coolant 1L", "Fluids", "bottle", 260, 420, 12, 5, 2),
    ("FLT-AIR-01", "Air filter", "Filters", "pcs", 280, 450, 3, 4, 1), ("FLT-OIL-01", "Oil filter", "Filters", "pcs", 180, 320, 15, 6, 1),
    ("FLT-CAB-01", "Cabin filter", "Filters", "pcs", 220, 380, 9, 4, 1), ("BAT-55-01", "Battery 55Ah", "Electrical", "pcs", 3900, 5200, 2, 3, 1),
    ("SPK-PLG-01", "Spark plug", "Electrical", "pcs", 150, 260, 24, 8, 1), ("WPR-BLD-01", "Wiper blade", "Body", "pcs", 200, 350, 0, 4, 0),
    ("BLB-HL-01", "Headlamp bulb", "Electrical", "pcs", 120, 220, 18, 6, 1), ("TYR-185-01", "Tyre 185/65 R15", "Tyres", "pcs", 3200, 4300, 6, 4, 0),
]
CUSTOMERS = [("Arjun Nair", "9845012345"), ("Priya Menon", "9886098860"), ("Sameer Khan", "9900112233"), ("Lakshmi Iyer", "9741055667"), ("Rohit Verma", "9620044556")]
VEHICLES = [(0, "KA 01 MN 4521", "Maruti", "Swift", 2019), (0, "KA 03 AB 7788", "Honda", "City", 2021), (1, "KA 05 JK 1209", "Hyundai", "i20", 2018),
            (2, "MH 12 DE 1433", "Tata", "Nexon", 2022), (3, "KA 51 EQ 9034", "Toyota", "Innova", 2016), (4, "TN 09 BX 3310", "Kia", "Seltos", 2020)]
# vehicle, complaint, status, priority, promised(days), mechanic(email), bay, parts_waiting, issues, payment(method, days ago), lines [("s2", qty) | ("BRK-PAD-01", qty)]
JOBS = [
    (0, "Grinding noise when braking", "Received", "Urgent", 1, None, None, False, {"br": "Grinding noise"}, None, []),
    (2, "Periodic service due at 40,000 km", "Received", "Normal", 3, None, None, False, {}, None, []),
    (3, "AC not cooling", "In progress", "Urgent", -1, "imran", 2, False, {"ac": "AC not cooling"}, None, [("s5", 1)]),
    (4, "Steering pulls to the left", "In progress", "Normal", 1, "suresh", 4, False, {"su": "Steering pulls"}, None, [("s4", 1)]),
    (1, "Battery drains overnight", "In progress", "Low", -2, "deepak", 5, True, {"ba": "Not holding charge"}, None, []),
    (5, "Oil change and general check", "Ready", "Normal", 0, "imran", None, False, {}, None, [("s2", 1), ("OIL-4L-01", 1)]),
    (2, "Wiper replacement", "Delivered", "Low", -3, "suresh", None, False, {}, ("UPI", 3), [("s1", 1)]),
    (0, "Wheel alignment", "Ready", "Normal", -1, "farhan", None, False, {"fl": "Wheel wobble", "fr": "Worn tread"}, None, [("s4", 1)]),
    (4, "Brake pads replaced", "Delivered", "Normal", -2, "deepak", None, False, {}, ("UPI", 1), [("BRK-PAD-01", 1), ("s3", 1)]),
    (1, "Battery replacement", "Delivered", "Low", -3, "farhan", None, False, {}, ("Card", 2), [("BAT-55-01", 1)]),
]


def reference_data(db: Session) -> None:
    """Roles, permissions and the role→permission links. Safe to run again: it only adds what is missing."""
    have = {p.code: p for p in db.scalars(select(Permission)).all()}
    for code in perm.ALL:
        if code not in have:
            have[code] = Permission(code=code)
            db.add(have[code])
    roles = {r.name: r for r in db.scalars(select(Role)).all()}
    for name in perm.ROLE_PERMISSIONS:
        if name not in roles:
            roles[name] = Role(name=name)
            db.add(roles[name])
    db.flush()
    linked = {(l.role_id, l.permission_id) for l in db.scalars(select(RolePermission)).all()}
    for name, codes in perm.ROLE_PERMISSIONS.items():
        for code in codes:
            if (roles[name].id, have[code].id) not in linked:
                db.add(RolePermission(role_id=roles[name].id, permission_id=have[code].id))
    db.flush()


def wipe(db: Session) -> None:
    db.execute(text("TRUNCATE TABLE chunks, ingestion_jobs, documents, appointments, purchase_order_lines, purchase_orders, idempotency_keys, audit_log, stock_movements, job_events, job_lines, jobs, vehicles, customers, parts, suppliers, "
                    "users, role_permissions, permissions, roles RESTART IDENTITY CASCADE"))
    db.execute(text("ALTER SEQUENCE job_number_seq RESTART WITH 1001"))
    db.execute(text("ALTER SEQUENCE po_number_seq RESTART WITH 1001"))


def demo_data(db: Session) -> None:
    roles = {r.name: r for r in db.scalars(select(Role)).all()}
    users = {}
    for name, email, pw, role in DEMO_USERS:
        users[email.split("@")[0]] = u = User(name=name, email=email, password_hash=security.hash_password(pw), role_id=roles[role].id)
        db.add(u)
    sups = [Supplier(name=n, phone=ph, email=em) for n, ph, em in SUPPLIERS]
    db.add_all(sups)
    db.flush()
    owner, advisor = users["ravi"], users["meera"]
    jobs_use: dict = {}
    for _, _, _, _, _, _, _, _, _, _, lines in JOBS:
        for key, qty in lines:
            jobs_use[key] = jobs_use.get(key, 0) + qty
    parts = {}
    for sku, name, cat, unit, cost, sale, final, reorder, si in PARTS:
        part = Part(sku=sku, name=name, category=cat, unit=unit, cost_price=Decimal(cost), sale_price=Decimal(sale), reorder_level=reorder, supplier_id=sups[si].id, stock_qty=0)
        db.add(part)
        db.flush()
        parts[sku] = part
        opening = final + jobs_use.get(sku, 0)   # so that after the demo jobs have used stock, the shelf shows `final`
        if opening:
            store._move_stock(db, part.id, opening, "receive", owner.id, note="Opening stock")
    custs = [Customer(name=n, phone=ph) for n, ph in CUSTOMERS]
    db.add_all(custs)
    db.flush()
    vehs = [Vehicle(customer_id=custs[c].id, registration=r, make=mk, model=md, year=y) for c, r, mk, md, y in VEHICLES]
    db.add_all(vehs)
    db.flush()
    services = {s["id"]: s for s in store.SERVICES}
    today, now = date.today(), datetime.now(timezone.utc)
    for v, complaint, status, prio, due, mech, bay, waiting, issues, pay, lines in JOBS:
        number = f"GD-{db.scalar(text('SELECT nextval(:s)'), {'s': 'job_number_seq'})}"
        job = Job(number=number, vehicle_id=vehs[v].id, complaint=complaint, status=status, priority=prio, promised_date=today + timedelta(days=due),
                  mechanic_id=users[mech].id if mech else None, bay=bay, parts_waiting=waiting, issues=issues, created_by=advisor.id,
                  payment_method=pay[0] if pay else None, paid_at=now - timedelta(days=pay[1]) if pay else None)
        db.add(job)
        db.flush()
        store._log(db, job, advisor.id, "created", f"{vehs[v].registration} · {complaint}")
        for key, qty in lines:
            if key in services:
                db.add(JobLine(job_id=job.id, description=services[key]["name"], qty=qty, unit_price=Decimal(services[key]["price"])))
            else:
                part = parts[key]
                store._move_stock(db, part.id, -qty, "issue", users[mech].id if mech else advisor.id, job_id=job.id, note=f"Used on {number}")
                db.add(JobLine(job_id=job.id, part_id=part.id, description=f"Part: {part.name}", qty=qty, unit_price=part.sale_price))
        if mech:
            store._log(db, job, advisor.id, "mechanic", users[mech].name)
        if status != "Received":
            store._log(db, job, advisor.id, "status", f"Received → {status}")
        if pay:
            store._log(db, job, advisor.id, "paid", pay[0])
    db.flush()


def main() -> None:
    reset = "--reset" in sys.argv
    with SessionLocal() as db:
        if reset:
            wipe(db)
        reference_data(db)
        if db.scalar(select(User.id).limit(1)) is None:
            demo_data(db)
            print("Demo data loaded.")
        else:
            print("Database already has users: left as it is. Use --reset to start again.")
        db.commit()
    print("Demo logins: ravi@garage.demo / owner123 (Owner), meera@garage.demo / advisor123 (Advisor), imran@garage.demo / mechanic123 (Mechanic)")
    print("These are development passwords only. Change them in any shared environment.")


if __name__ == "__main__":
    main()
