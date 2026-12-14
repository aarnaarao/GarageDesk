"""Starting data, loaded when the server starts and by POST /api/reset."""
from datetime import date, timedelta
from functools import lru_cache

import security


def day(n: int) -> str:
    return (date.today() + timedelta(days=n)).isoformat()


def _job(id_, number, vehicle, complaint, status, priority, promised, mech, bay=None, parts=False, issues=None, method=None, paid=None):
    return {"id": id_, "number": number, "vehicleId": vehicle, "complaint": complaint, "status": status, "priority": priority,
            "promisedDate": promised, "mechanicId": mech, "paymentMethod": method, "paidAt": paid, "bay": bay,
            "partsWaiting": parts, "issues": issues or {}, "version": 1}


@lru_cache(maxsize=1)
def _demo_users() -> tuple:
    rows = [("u1", "Meera Rao", "meera@garage.demo", "advisor123", "Advisor", None),
            ("u2", "Imran Sheikh", "imran@garage.demo", "mechanic123", "Mechanic", "m1"),
            ("u3", "Ravi Menon", "ravi@garage.demo", "owner123", "Owner", None)]
    out = []
    for id_, name, email, pw, role, mech in rows:
        salt, digest = security.hash_password(pw)
        out.append({"id": id_, "name": name, "email": email, "salt": salt, "hash": digest, "role": role, "mechanicId": mech})
    return tuple(out)


def make_seed() -> dict:
    return {
        "users": [dict(u) for u in _demo_users()],
        "mechanics": [{"id": "m1", "name": "Imran Sheikh"}, {"id": "m2", "name": "Suresh Kumar"},
                      {"id": "m3", "name": "Deepak Rao"}, {"id": "m4", "name": "Farhan Ali"}],
        "customers": [{"id": "c1", "name": "Arjun Nair", "phone": "9845012345"}, {"id": "c2", "name": "Priya Menon", "phone": "9886098860"},
                      {"id": "c3", "name": "Sameer Khan", "phone": "9900112233"}, {"id": "c4", "name": "Lakshmi Iyer", "phone": "9741055667"},
                      {"id": "c5", "name": "Rohit Verma", "phone": "9620044556"}],
        "vehicles": [
            {"id": "v1", "customerId": "c1", "registration": "KA 01 MN 4521", "make": "Maruti", "model": "Swift", "year": 2019},
            {"id": "v2", "customerId": "c1", "registration": "KA 03 AB 7788", "make": "Honda", "model": "City", "year": 2021},
            {"id": "v3", "customerId": "c2", "registration": "KA 05 JK 1209", "make": "Hyundai", "model": "i20", "year": 2018},
            {"id": "v4", "customerId": "c3", "registration": "MH 12 DE 1433", "make": "Tata", "model": "Nexon", "year": 2022},
            {"id": "v5", "customerId": "c4", "registration": "KA 51 EQ 9034", "make": "Toyota", "model": "Innova", "year": 2016},
            {"id": "v6", "customerId": "c5", "registration": "TN 09 BX 3310", "make": "Kia", "model": "Seltos", "year": 2020}],
        "jobs": [
            _job("j1", "GD-1001", "v1", "Grinding noise when braking", "Received", "Urgent", day(1), None, issues={"br": "Grinding noise"}),
            _job("j2", "GD-1002", "v3", "Periodic service due at 40,000 km", "Received", "Normal", day(3), None),
            _job("j3", "GD-1003", "v4", "AC not cooling", "In progress", "Urgent", day(-1), "m1", bay=2, issues={"ac": "AC not cooling"}),
            _job("j4", "GD-1004", "v5", "Steering pulls to the left", "In progress", "Normal", day(1), "m2", bay=4, issues={"su": "Steering pulls"}),
            _job("j5", "GD-1005", "v2", "Battery drains overnight", "In progress", "Low", day(-2), "m3", bay=5, parts=True, issues={"ba": "Not holding charge"}),
            _job("j6", "GD-1006", "v6", "Oil change and general check", "Ready", "Normal", day(0), "m1"),
            _job("j7", "GD-1007", "v3", "Wiper replacement", "Delivered", "Low", day(-3), "m2", method="UPI", paid=day(-3)),
            _job("j8", "GD-1008", "v1", "Wheel alignment", "Ready", "Normal", day(-1), "m4", issues={"fl": "Wheel wobble", "fr": "Worn tread"}),
            _job("j9", "GD-1009", "v5", "Brake pads replaced", "Delivered", "Normal", day(-2), "m3", method="UPI", paid=day(-1)),
            _job("j10", "GD-1010", "v2", "Battery replacement", "Delivered", "Low", day(-3), "m4", method="Card", paid=day(-2))],
        "lines": [
            {"id": "l1", "jobId": "j3", "serviceId": "s5", "description": "AC gas top-up", "qty": 1, "unitPrice": 1800},
            {"id": "l2", "jobId": "j4", "serviceId": "s4", "description": "Wheel alignment and balancing", "qty": 1, "unitPrice": 1100},
            {"id": "l3", "jobId": "j6", "serviceId": "s2", "description": "Oil and filter change", "qty": 1, "unitPrice": 1200},
            {"id": "l4", "jobId": "j6", "serviceId": "p2", "description": "Part: engine oil 4L", "qty": 1, "unitPrice": 1900},
            {"id": "l5", "jobId": "j7", "serviceId": "s1", "description": "General service", "qty": 1, "unitPrice": 2500},
            {"id": "l6", "jobId": "j8", "serviceId": "s4", "description": "Wheel alignment and balancing", "qty": 1, "unitPrice": 1100},
            {"id": "l7", "jobId": "j9", "serviceId": "p1", "description": "Part: brake pads (set)", "qty": 1, "unitPrice": 2200},
            {"id": "l8", "jobId": "j9", "serviceId": "s3", "description": "Brake inspection and adjustment", "qty": 1, "unitPrice": 800},
            {"id": "l9", "jobId": "j10", "serviceId": "p4", "description": "Part: battery 55Ah", "qty": 1, "unitPrice": 5200}],
        "stock": {"p1": 5, "p2": 7, "p3": 3, "p4": 2},
    }
