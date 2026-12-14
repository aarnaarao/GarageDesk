"""The only file that touches the in-memory data. Routes call these functions and nothing else.

Concepts in here: a lock (requests run in threads), an audit log, optimistic concurrency (job version),
idempotency keys, parts stock, and reports.
"""
import functools
import threading
import time
import uuid
from datetime import date, datetime, timedelta

import security
import seed
import totals
from errors import AppError

STATUSES = ["Received", "In progress", "Ready", "Delivered"]
PRIORITY_RANK = {"Low": 0, "Normal": 1, "Urgent": 2}
BAYS = 6
LOW_STOCK = 3
SERVICES = [
    {"id": "s1", "name": "General service", "price": 2500, "kind": "service"}, {"id": "s2", "name": "Oil and filter change", "price": 1200, "kind": "service"},
    {"id": "s3", "name": "Brake inspection and adjustment", "price": 800, "kind": "service"}, {"id": "s4", "name": "Wheel alignment and balancing", "price": 1100, "kind": "service"},
    {"id": "s5", "name": "AC gas top-up", "price": 1800, "kind": "service"}, {"id": "p1", "name": "Part: brake pads (set)", "price": 2200, "kind": "part"},
    {"id": "p2", "name": "Part: engine oil 4L", "price": 1900, "kind": "part"}, {"id": "p3", "name": "Part: air filter", "price": 450, "kind": "part"},
    {"id": "p4", "name": "Part: battery 55Ah", "price": 5200, "kind": "part"},
]
DB: dict = {}
LOCK = threading.RLock()


def locked(fn):
    """Requests run in a thread pool, so every change to the data happens under one lock."""
    @functools.wraps(fn)
    def wrapper(*a, **k):
        with LOCK:
            return fn(*a, **k)
    return wrapper


SESSION_TTL = 8 * 3600     # a login lasts 8 hours (or until the server restarts)
MAX_FAILS, WINDOW = 5, 300   # 5 wrong passwords in 5 minutes locks that email for a while


@locked
def reset(full: bool = False) -> None:
    """Restore the garage data. People who are logged in stay logged in, unless full=True (used by tests)."""
    keep = None if full or "users" not in DB else (DB["users"], DB["sessions"], DB["attempts"])
    DB.clear()
    DB.update(seed.make_seed())
    DB["events"], DB["idem"], DB["sessions"], DB["attempts"] = [], {}, {}, {}
    if keep:
        DB["users"], DB["sessions"], DB["attempts"] = keep
        for u in DB["users"]:  # a mechanic who signed up keeps their mechanic record
            mid = u.get("mechanicId")
            if mid and not any(m["id"] == mid for m in DB["mechanics"]):
                DB["mechanics"].append({"id": mid, "name": u["name"]})


reset()


def _find(rows, row_id, what):
    for r in rows:
        if r["id"] == row_id:
            return r
    raise AppError(404, f"{what} not found.")


def _used_bays(except_id=None) -> set:
    return {j["bay"] for j in DB["jobs"] if j["status"] == "In progress" and j.get("bay") and j["id"] != except_id}


def _log(job, actor, action, detail=""):
    DB["events"].append({"id": str(uuid.uuid4()), "jobId": job["id"], "jobNumber": job["number"], "at": datetime.now().isoformat(timespec="seconds"),
                         "actor": actor, "action": action, "detail": str(detail)})


def _check(job, expected):
    if expected is not None and expected != job["version"]:
        raise AppError(409, "This job was changed by someone else. Reload and try again.")


def _touch(job):
    job["version"] += 1


def idempotent(scope, key, fn):
    """Same Idempotency-Key twice returns the first result instead of doing the work again."""
    if not key:
        return fn(), False
    with LOCK:
        k = f"{scope}:{key}"
        if k in DB["idem"]:
            return DB["idem"][k], True
        result = fn()
        DB["idem"][k] = result
        return result, False


def view(job: dict) -> dict:
    vehicle = _find(DB["vehicles"], job["vehicleId"], "Vehicle")
    customer = _find(DB["customers"], vehicle["customerId"], "Customer")
    mech = next((m for m in DB["mechanics"] if m["id"] == job["mechanicId"]), None)
    lines = [{**l, "amount": totals.line_total(l)} for l in DB["lines"] if l["jobId"] == job["id"]]
    return {**job, "vehicle": vehicle, "customer": customer, "mechanic": mech, "lines": lines,
            "subtotal": totals.subtotal(lines), "gst": totals.gst(lines), "total": totals.total(lines),
            "paid": bool(job.get("paidAt")), "overdue": totals.is_overdue(job), "daysLate": totals.days_late(job), "unpaid": totals.is_unpaid(job)}


def list_jobs(status=None, q=None, priority=None, mechanic_id=None, overdue=None, unpaid=None, sort="number", order="asc", limit=100, offset=0):
    """Returns (page of jobs, total matching) so the route can send X-Total-Count."""
    if status is not None and status not in STATUSES:
        raise AppError(422, "Unknown status.", {"status": "Use one of: " + ", ".join(STATUSES)})
    rows = [view(j) for j in DB["jobs"]]
    if status:
        rows = [r for r in rows if r["status"] == status]
    if priority:
        rows = [r for r in rows if r["priority"] == priority]
    if mechanic_id:
        rows = [r for r in rows if r["mechanicId"] == mechanic_id]
    if overdue is not None:
        rows = [r for r in rows if r["overdue"] == overdue]
    if unpaid is not None:
        rows = [r for r in rows if r["unpaid"] == unpaid]
    if q and q.strip():
        n = q.strip().lower()
        rows = [r for r in rows if n in " ".join([r["vehicle"]["registration"], r["customer"]["name"], (r["mechanic"] or {}).get("name", ""), r["number"]]).lower()]
    keyfn = {"number": lambda r: int(r["number"][3:]), "promisedDate": lambda r: r["promisedDate"], "priority": lambda r: PRIORITY_RANK[r["priority"]]}[sort]
    rows.sort(key=keyfn, reverse=(order == "desc"))
    return rows[offset: offset + limit], len(rows)


def get_job(job_id):
    return view(_find(DB["jobs"], job_id, "Job"))


@locked
def create_job(p, actor="Advisor"):
    customer = next((c for c in DB["customers"] if c["phone"] == p.customer.phone), None)
    if not customer:
        customer = {"id": str(uuid.uuid4()), "name": p.customer.name, "phone": p.customer.phone}
        DB["customers"].append(customer)
    vehicle = next((v for v in DB["vehicles"] if v["registration"] == p.vehicle.registration), None)
    if not vehicle:
        vehicle = {"id": str(uuid.uuid4()), "customerId": customer["id"], **p.vehicle.model_dump()}
        DB["vehicles"].append(vehicle)
    n = max((int(j["number"][3:]) for j in DB["jobs"]), default=1000) + 1
    job = {"id": str(uuid.uuid4()), "number": f"GD-{n}", "vehicleId": vehicle["id"], "complaint": p.complaint, "status": "Received",
           "priority": p.priority, "promisedDate": p.promisedDate.isoformat(), "mechanicId": None, "paymentMethod": None, "paidAt": None,
           "bay": None, "partsWaiting": False, "issues": p.issues, "version": 1}
    DB["jobs"].append(job)
    _log(job, actor, "created", f"{vehicle['registration']} · {p.complaint}")
    return view(job)


def _move(job, new):
    if new == "Delivered" and not job.get("paidAt"):
        raise AppError(409, "Record payment before handing the car over.")
    if new == "In progress" and not job.get("bay"):
        free = [b for b in range(1, BAYS + 1) if b not in _used_bays(job["id"])]
        if not free:
            raise AppError(409, "All six bays are busy. Finish a job to free one.")
        job["bay"] = free[0]
    if new != "In progress":
        job["bay"] = None
    job["status"] = new


@locked
def patch_job(job_id, patch: dict, actor="Advisor", expected=None):
    job = _find(DB["jobs"], job_id, "Job")
    _check(job, expected)
    if job.get("paidAt") and set(patch) - {"status"}:
        raise AppError(409, "Paid jobs are read-only.")
    mech_name = None
    if patch.get("mechanicId"):
        mech = next((m for m in DB["mechanics"] if m["id"] == patch["mechanicId"]), None)
        if not mech:
            raise AppError(422, "Unknown mechanic.", {"mechanicId": "Unknown mechanic."})
        mech_name = mech["name"]
    if patch.get("status") and patch["status"] != job["status"]:
        old = job["status"]
        _move(job, patch["status"])
        _log(job, actor, "status", f"{old} → {job['status']}")
    if "mechanicId" in patch and patch["mechanicId"] != job["mechanicId"]:
        job["mechanicId"] = patch["mechanicId"]
        _log(job, actor, "mechanic", mech_name or "Unassigned")
    for key in ("priority", "partsWaiting", "issues"):
        if patch.get(key) is not None and patch[key] != job[key]:
            job[key] = patch[key]
            _log(job, actor, key, patch[key] if key != "issues" else f"{len(patch[key])} flagged")
    if patch.get("promisedDate") is not None and patch["promisedDate"].isoformat() != job["promisedDate"]:
        job["promisedDate"] = patch["promisedDate"].isoformat()
        _log(job, actor, "promisedDate", job["promisedDate"])
    if patch.get("bay") is not None and patch["bay"] != job.get("bay"):
        if job["status"] != "In progress":
            raise AppError(409, "Only a car in progress can hold a bay.")
        if not 1 <= patch["bay"] <= BAYS:
            raise AppError(422, "Bay must be 1 to 6.", {"bay": "Bay must be 1 to 6."})
        if patch["bay"] in _used_bays(job["id"]):
            raise AppError(409, f"Bay {patch['bay']} is already taken.")
        job["bay"] = patch["bay"]
        _log(job, actor, "bay", patch["bay"])
    _touch(job)
    return view(job)


@locked
def add_line(job_id, service_id, qty, actor="Advisor", expected=None):
    job = _find(DB["jobs"], job_id, "Job")
    _check(job, expected)
    if job.get("paidAt"):
        raise AppError(409, "Paid jobs are read-only.")
    svc = _find(SERVICES, service_id, "Service")
    if svc["kind"] == "part":
        have = DB["stock"][svc["id"]]
        if qty > have:
            raise AppError(409, f"Only {have} in stock for {svc['name']}.", {"qty": f"Only {have} in stock."})
        DB["stock"][svc["id"]] = have - qty
    DB["lines"].append({"id": str(uuid.uuid4()), "jobId": job_id, "serviceId": svc["id"], "description": svc["name"], "qty": qty, "unitPrice": svc["price"]})
    _log(job, actor, "line_added", f"{svc['name']} × {qty}")
    _touch(job)
    return view(job)


@locked
def remove_line(job_id, line_id, actor="Advisor", expected=None):
    job = _find(DB["jobs"], job_id, "Job")
    _check(job, expected)
    if job.get("paidAt"):
        raise AppError(409, "Paid jobs are read-only.")
    line = next((l for l in DB["lines"] if l["id"] == line_id and l["jobId"] == job_id), None)
    if not line:
        raise AppError(404, "Line not found.")
    DB["lines"].remove(line)
    if line.get("serviceId") in DB["stock"]:
        DB["stock"][line["serviceId"]] += line["qty"]
    _log(job, actor, "line_removed", f"{line['description']} × {line['qty']}")
    _touch(job)
    return view(job)


@locked
def pay(job_id, method, actor="Advisor", expected=None):
    job = _find(DB["jobs"], job_id, "Job")
    _check(job, expected)
    if job.get("paidAt"):
        raise AppError(409, "This job is already paid.")
    if not any(l["jobId"] == job_id for l in DB["lines"]):
        raise AppError(409, "Add at least one line before taking payment.")
    job["paymentMethod"], job["paidAt"] = method, date.today().isoformat()
    _touch(job)
    _log(job, actor, "paid", f"{method} · ₹{totals.total([l for l in DB['lines'] if l['jobId'] == job_id])}")
    return view(job)


def job_count() -> int:
    return len(DB["jobs"])


def mechanics():
    return DB["mechanics"]


def services():
    out = []
    for s in SERVICES:
        stock = DB["stock"].get(s["id"]) if s["kind"] == "part" else None
        out.append({**s, "stock": stock, "lowStock": stock is not None and stock <= LOW_STOCK})
    return out


def parts():
    return [s for s in services() if s["kind"] == "part"]


def customers():
    out = []
    for c in DB["customers"]:
        vs = [{**v, "jobs": [{k: j[k] for k in ("id", "number", "complaint", "promisedDate", "status")} for j in DB["jobs"] if j["vehicleId"] == v["id"]]}
              for v in DB["vehicles"] if v["customerId"] == c["id"]]
        out.append({**c, "vehicles": vs})
    return out


def history(job_id):
    _find(DB["jobs"], job_id, "Job")
    return [e for e in reversed(DB["events"]) if e["jobId"] == job_id]


def activity(limit=10):
    return list(reversed(DB["events"]))[:limit]


def revenue(days=7):
    today = date.today()
    views = [view(j) for j in DB["jobs"] if j.get("paidAt")]
    out = []
    for k in range(days - 1, -1, -1):
        d = today - timedelta(days=k)
        paid = [v for v in views if v["paidAt"] == d.isoformat()]
        out.append({"date": d.isoformat(), "label": "Today" if k == 0 else d.strftime("%a"), "revenue": round(sum(v["total"] for v in paid), 2), "jobs": len(paid)})
    return out


def dashboard():
    views = [view(j) for j in DB["jobs"]]
    open_ = [v for v in views if v["status"] != "Delivered"]
    overdue = sorted([v for v in views if v["overdue"]], key=lambda v: -v["daysLate"])
    unpaid = [v for v in views if v["unpaid"]]
    outstanding = round(sum(v["total"] for v in unpaid), 2)
    paid_val = round(sum(v["total"] for v in views if v["paid"]), 2)
    billed = paid_val + outstanding
    today = date.today()
    used = len(_used_bays())
    due = []
    for k in range(7):
        d = today + timedelta(days=k)
        due.append({"label": "Today" if k == 0 else d.strftime("%a"), "count": sum(1 for v in open_ if v["promisedDate"] == d.isoformat())})
    return {
        "counts": {s: sum(1 for v in views if v["status"] == s) for s in STATUSES},
        "inGarage": len(open_), "overdue": overdue, "unpaid": unpaid, "outstanding": outstanding,
        "collectedToday": round(sum(v["total"] for v in views if v["paidAt"] == today.isoformat()), 2),
        "collectionRate": round(paid_val / billed * 100) if billed else 100,
        "onTimeRate": round((len(open_) - len(overdue)) / len(open_) * 100) if open_ else 100,
        "bayUtilisation": round(used / BAYS * 100), "waitingParts": sum(1 for v in open_ if v["partsWaiting"]),
        "dueByDay": due,
        "workload": [{"mechanic": m, "open": sum(1 for v in open_ if v["mechanicId"] == m["id"])} for m in DB["mechanics"]],
    }


# ---- accounts and sessions
def user_view(u: dict) -> dict:
    return {k: u[k] for k in ("id", "name", "email", "role", "mechanicId")}  # never the salt or hash


@locked
def register(name, email, password, role) -> dict:
    if any(u["email"] == email for u in DB["users"]):
        raise AppError(409, "An account with this email already exists.", {"email": "An account with this email already exists."})
    salt, digest = security.hash_password(password)
    mech_id = None
    if role == "Mechanic":  # a new mechanic can be assigned jobs straight away
        mech_id = str(uuid.uuid4())
        DB["mechanics"].append({"id": mech_id, "name": name})
    user = {"id": str(uuid.uuid4()), "name": name, "email": email, "salt": salt, "hash": digest, "role": role, "mechanicId": mech_id}
    DB["users"].append(user)
    return user


@locked
def authenticate(email, password) -> dict:
    key, now = email.strip().lower(), time.time()
    fails = [t for t in DB["attempts"].get(key, []) if now - t < WINDOW]
    if len(fails) >= MAX_FAILS:
        raise AppError(429, f"Too many attempts. Try again in {int(WINDOW - (now - fails[0])) + 1} seconds.")
    user = next((u for u in DB["users"] if u["email"] == key), None)
    ok = security.verify_password(password, user["salt"], user["hash"]) if user else (security.verify_password(password, *security.dummy()) and False)
    if not ok:
        DB["attempts"][key] = fails + [now]
        raise AppError(401, "Incorrect email or password.")  # same message for a wrong email and a wrong password
    DB["attempts"].pop(key, None)
    return user


@locked
def start_session(user) -> str:
    token = security.new_token()
    DB["sessions"][token] = {"userId": user["id"], "expires": time.time() + SESSION_TTL}
    return token


@locked
def session_user(token):
    s = DB["sessions"].get(token)
    if not s:
        return None
    if s["expires"] < time.time():
        DB["sessions"].pop(token, None)
        return None
    return next((u for u in DB["users"] if u["id"] == s["userId"]), None)


@locked
def end_session(token) -> None:
    DB["sessions"].pop(token, None)
