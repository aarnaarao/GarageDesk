"""The single data door. Routes call these functions; nothing else touches the database.

Every function takes the request's session first. The session commits once when the request succeeds and rolls back on any error
(see database.get_db), so a multi-step change like "issue stock + add the line + write the event" is one transaction.
"""
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import Integer as Integer_, case, func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

import permissions as perm
import security
import totals
from errors import AppError
from models import (Appointment, AuditLog, Customer, IdempotencyKey, Job, JobEvent, JobLine, Part, Permission, Role, RolePermission,
                    StockMovement, Supplier, User, Vehicle, PurchaseOrder, PurchaseOrderLine)
from permissions import Principal

STATUSES = ["Received", "In progress", "Ready", "Delivered"]
PRIORITY_RANK = {"Low": 0, "Normal": 1, "Urgent": 2}
BAYS = 6
MAX_FAILS, WINDOW = 5, 300            # 5 wrong passwords in 5 minutes locks that email for a while
NOW = func.clock_timestamp()          # real time, so rows written in one transaction still sort in order
SERVICES = [
    {"id": "s1", "name": "General service", "price": 2500}, {"id": "s2", "name": "Oil and filter change", "price": 1200},
    {"id": "s3", "name": "Brake inspection and adjustment", "price": 800}, {"id": "s4", "name": "Wheel alignment and balancing", "price": 1100},
    {"id": "s5", "name": "AC gas top-up", "price": 1800},
]


# ------------------------------------------------------------------ small helpers
def _uuid(value, what="Record") -> uuid.UUID:
    try:
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
    except ValueError:
        raise AppError(404, f"{what} not found.")


def _get(db: Session, model, value, what: str, lock: bool = False):
    stmt = select(model).where(model.id == _uuid(value, what))
    row = db.scalar(stmt.with_for_update() if lock else stmt)
    if row is None:
        raise AppError(404, f"{what} not found.")
    return row


def _iso(dt: datetime | None) -> str | None:
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds") if dt else None


def _local_date(dt: datetime | None) -> str | None:
    return dt.astimezone().date().isoformat() if dt else None


def _f(x) -> float:
    return float(x)


def audit(db: Session, user_id, action: str, entity: str, entity_id=None, detail: str = "") -> None:
    db.add(AuditLog(user_id=user_id, action=action, entity=entity, entity_id=None if entity_id is None else str(entity_id)[:64],
                    detail=detail, created_at=NOW))


def _log(db: Session, job: Job, user_id, action: str, detail="") -> None:
    db.add(JobEvent(job_id=job.id, user_id=user_id, action=action, detail=str(detail), created_at=NOW))


def _paged(db: Session, stmt, limit: int, offset: int):
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    return db.scalars(stmt.limit(limit).offset(offset)).unique().all(), total


def _escape(q: str) -> str:
    return q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# ------------------------------------------------------------------ users and sessions
def load_principal(db: Session, user_id: uuid.UUID) -> Principal | None:
    """Called on every request, so a deactivated user is locked out at once even with an unexpired token."""
    user = db.scalar(select(User).options(joinedload(User.role)).where(User.id == user_id))
    if user is None or not user.is_active:
        return None
    codes = db.scalars(select(Permission.code).join(RolePermission, RolePermission.permission_id == Permission.id)
                       .where(RolePermission.role_id == user.role_id)).all()
    return Principal(id=user.id, name=user.name, email=user.email, role=user.role.name, permissions=frozenset(codes), must_change=user.must_change_password)


def me_view(db: Session, p: Principal) -> dict:
    user = db.get(User, p.id)
    return {"id": str(p.id), "name": p.name, "email": p.email, "role": p.role, "permissions": sorted(p.permissions),
            "mechanicId": str(p.id) if p.role == "Mechanic" else None, "mustChangePassword": user.must_change_password}


def user_view(u: User) -> dict:
    return {"id": str(u.id), "name": u.name, "email": u.email, "role": u.role.name, "isActive": u.is_active,
            "mustChangePassword": u.must_change_password, "createdAt": _iso(u.created_at), "lastLoginAt": _iso(u.last_login_at)}


def authenticate(db: Session, email: str, password: str) -> User:
    key = email.strip().lower()
    since = datetime.now(timezone.utc) - timedelta(seconds=WINDOW)
    last_ok = db.scalar(select(func.max(AuditLog.created_at)).where(AuditLog.action == "login.success", AuditLog.entity_id == key[:64]))
    start = max(since, last_ok) if last_ok else since
    fails = db.scalars(select(AuditLog.created_at).where(AuditLog.action == "login.failed", AuditLog.entity_id == key[:64],
                                                         AuditLog.created_at > start).order_by(AuditLog.created_at)).all()
    if len(fails) >= MAX_FAILS:
        wait = int(WINDOW - (datetime.now(timezone.utc) - fails[0]).total_seconds()) + 1
        raise AppError(429, f"Too many attempts. Try again in {max(wait, 1)} seconds.")
    user = db.scalar(select(User).options(joinedload(User.role)).where(User.email == key))
    # An unknown email still runs a bcrypt check, so the response time does not reveal whether the account exists.
    ok = security.verify_password(password, user.password_hash if user else security.dummy_hash())
    if user is None or not ok or not user.is_active:
        audit(db, user.id if user else None, "login.failed", "session", key)
        db.commit()   # keep the failed attempt even though the request ends in an error
        raise AppError(401, "Incorrect email or password.")   # one message for every kind of failure
    user.last_login_at = datetime.now(timezone.utc)
    audit(db, user.id, "login.success", "session", key)
    return user


def list_users(db: Session, q=None, role=None, active=None, sort="name", order="asc", limit=50, offset=0):
    stmt = select(User).join(Role).options(joinedload(User.role))
    if q and q.strip():
        like = f"%{_escape(q)}%"
        stmt = stmt.where(or_(User.name.ilike(like, escape="\\"), User.email.ilike(like, escape="\\")))
    if role:
        stmt = stmt.where(Role.name == role)
    if active is not None:
        stmt = stmt.where(User.is_active == active)
    col = {"name": User.name, "email": User.email, "role": Role.name, "createdAt": User.created_at, "lastLoginAt": User.last_login_at}[sort]
    stmt = stmt.order_by(col.desc().nulls_last() if order == "desc" else col.asc().nulls_last(), User.id)
    rows, total = _paged(db, stmt, limit, offset)
    return [user_view(u) for u in rows], total


def _role(db: Session, name: str) -> Role:
    role = db.scalar(select(Role).where(Role.name == name))
    if role is None:
        raise AppError(422, "Unknown role.", {"role": "Unknown role."})
    return role


def create_user(db: Session, actor: Principal, body) -> dict:
    if db.scalar(select(User.id).where(User.email == body.email)):
        raise AppError(409, "An account with this email already exists.", {"email": "An account with this email already exists."})
    user = User(email=body.email, name=body.name, password_hash=security.hash_password(body.password), role_id=_role(db, body.role).id,
                must_change_password=body.mustChangePassword)
    db.add(user)
    db.flush()
    audit(db, actor.id, "user.created", "user", user.id, f"{user.email} as {body.role}")
    return user_view(db.scalar(select(User).options(joinedload(User.role)).where(User.id == user.id)))


def _active_owners_locked(db: Session) -> list[User]:
    return db.scalars(select(User).join(Role).where(Role.name == "Owner", User.is_active.is_(True)).with_for_update()).all()


def patch_user(db: Session, actor: Principal, user_id, patch: dict) -> dict:
    user = _get(db, User, user_id, "User", lock=True)
    db.refresh(user, attribute_names=["role"])
    owners = _active_owners_locked(db)       # lock the owners so two admins cannot each remove "the other" owner at once
    was_owner = user.role.name == "Owner" and user.is_active
    changes = []
    if patch.get("isActive") is False and user.id == actor.id:
        raise AppError(409, "You cannot deactivate your own account.")
    new_role = patch.get("role")
    leaving = was_owner and ((patch.get("isActive") is False) or (new_role is not None and new_role != "Owner"))
    if leaving and len(owners) <= 1:
        raise AppError(409, "There must be at least one active Owner.")
    if patch.get("name") is not None and patch["name"] != user.name:
        changes.append(f"name {user.name!r} → {patch['name']!r}")
        user.name = patch["name"]
    if new_role is not None and new_role != user.role.name:
        changes.append(f"role {user.role.name} → {new_role}")
        user.role_id = _role(db, new_role).id
    if patch.get("isActive") is not None and patch["isActive"] != user.is_active:
        changes.append("reactivated" if patch["isActive"] else "deactivated")
        user.is_active = patch["isActive"]
    db.flush()
    db.refresh(user)
    db.refresh(user, attribute_names=["role"])
    if changes:
        audit(db, actor.id, "user.updated", "user", user.id, f"{user.email}: " + ", ".join(changes))
    return user_view(user)


def reset_password(db: Session, actor: Principal, user_id, password: str, must_change: bool) -> dict:
    user = _get(db, User, user_id, "User", lock=True)
    user.password_hash = security.hash_password(password)
    user.must_change_password = must_change
    db.flush()
    audit(db, actor.id, "user.password_reset", "user", user.id, user.email)
    db.refresh(user, attribute_names=["role"])
    return user_view(user)


def change_password(db: Session, p: Principal, current: str, new: str) -> None:
    user = _get(db, User, p.id, "User", lock=True)
    if not security.verify_password(current, user.password_hash):
        raise AppError(422, "Your current password is not correct.", {"currentPassword": "Your current password is not correct."})
    if security.verify_password(new, user.password_hash):
        raise AppError(422, "Choose a password you have not used.", {"newPassword": "Choose a password you have not used."})
    user.password_hash = security.hash_password(new)
    user.must_change_password = False
    audit(db, p.id, "user.password_changed", "user", p.id)


def roles(db: Session) -> list[dict]:
    out = []
    for r in db.scalars(select(Role).order_by(Role.name)).all():
        codes = db.scalars(select(Permission.code).join(RolePermission, RolePermission.permission_id == Permission.id)
                           .where(RolePermission.role_id == r.id).order_by(Permission.code)).all()
        out.append({"id": str(r.id), "name": r.name, "permissions": list(codes)})
    return out


def mechanics(db: Session) -> list[dict]:
    rows = db.scalars(select(User).join(Role).where(Role.name == "Mechanic", User.is_active.is_(True)).order_by(User.name)).all()
    return [{"id": str(u.id), "name": u.name} for u in rows]


def list_audit(db: Session, action=None, user_id=None, entity=None, q=None, limit=50, offset=0):
    stmt = select(AuditLog).options(joinedload(AuditLog.user)).order_by(AuditLog.created_at.desc(), AuditLog.id)
    if action:
        stmt = stmt.where(AuditLog.action.like(f"{_escape(action)}%", escape="\\"))
    if entity:
        stmt = stmt.where(AuditLog.entity == entity)
    if user_id:
        stmt = stmt.where(AuditLog.user_id == _uuid(user_id, "User"))
    if q and q.strip():
        stmt = stmt.where(AuditLog.detail.ilike(f"%{_escape(q)}%", escape="\\"))
    rows, total = _paged(db, stmt, limit, offset)
    return [{"id": str(a.id), "at": _iso(a.created_at), "user": a.user.name if a.user else None, "action": a.action, "entity": a.entity,
             "entityId": a.entity_id, "detail": a.detail} for a in rows], total


# ------------------------------------------------------------------ inventory
def low(part: Part) -> bool:
    return part.stock_qty <= part.reorder_level


def part_view(part: Part, show_cost: bool) -> dict:
    s = part.supplier
    return {"id": str(part.id), "sku": part.sku, "name": part.name, "category": part.category, "unit": part.unit,
            "salePrice": _f(part.sale_price), "costPrice": _f(part.cost_price) if show_cost else None, "stockQty": part.stock_qty,
            "reorderLevel": part.reorder_level, "lowStock": low(part), "isActive": part.is_active,
            "supplier": {"id": str(s.id), "name": s.name, "phone": s.phone, "email": s.email} if s else None}


def _move_stock(db: Session, part_id, delta: int, kind: str, user_id, job_id=None, note=None) -> Part:
    """THE only place stock changes. Locks the part row, refuses to go below zero, and writes the movement in the same transaction."""
    part = db.scalar(select(Part).options(joinedload(Part.supplier)).where(Part.id == _uuid(part_id, "Part")).with_for_update(of=Part))
    if part is None:
        raise AppError(404, "Part not found.")
    new_qty = part.stock_qty + delta
    if new_qty < 0:
        msg = f"Only {part.stock_qty} {part.unit} in stock for {part.name}."
        raise AppError(409, msg, {"qty": msg})
    part.stock_qty = new_qty
    db.add(StockMovement(part_id=part.id, type=kind, qty=delta, job_id=job_id, user_id=user_id, note=note, created_at=NOW))
    db.flush()
    return part


def _supplier(db: Session, supplier_id) -> Supplier | None:
    if not supplier_id:
        return None
    s = db.get(Supplier, _uuid(supplier_id, "Supplier"))
    if s is None:
        raise AppError(422, "Unknown supplier.", {"supplierId": "Unknown supplier."})
    return s


def list_parts(db: Session, p: Principal, q=None, category=None, low_stock=None, active=True, sort="name", order="asc", limit=50, offset=0):
    stmt = select(Part).options(joinedload(Part.supplier))
    if active is not None:
        stmt = stmt.where(Part.is_active == active)
    if category:
        stmt = stmt.where(Part.category == category)
    if low_stock is not None:
        stmt = stmt.where((Part.stock_qty <= Part.reorder_level) == low_stock)
    if q and q.strip():
        like = f"%{_escape(q)}%"
        stmt = stmt.where(or_(Part.name.ilike(like, escape="\\"), Part.sku.ilike(like, escape="\\")))
    col = {"name": Part.name, "sku": Part.sku, "category": Part.category, "stockQty": Part.stock_qty, "salePrice": Part.sale_price}[sort]
    stmt = stmt.order_by(col.desc() if order == "desc" else col.asc(), Part.id)
    rows, total = _paged(db, stmt, limit, offset)
    show = p.can(perm.INVENTORY_WRITE)
    return [part_view(x, show) for x in rows], total


def categories(db: Session) -> list[str]:
    return list(db.scalars(select(Part.category).distinct().order_by(Part.category)).all())


def get_part(db: Session, p: Principal, part_id) -> dict:
    part = db.scalar(select(Part).options(joinedload(Part.supplier)).where(Part.id == _uuid(part_id, "Part")))
    if part is None:
        raise AppError(404, "Part not found.")
    return part_view(part, p.can(perm.INVENTORY_WRITE))


def create_part(db: Session, p: Principal, body) -> dict:
    if db.scalar(select(Part.id).where(Part.sku == body.sku)):
        raise AppError(409, "A part with this SKU already exists.", {"sku": "A part with this SKU already exists."})
    sup = _supplier(db, body.supplierId)
    part = Part(sku=body.sku, name=body.name, category=body.category, unit=body.unit, cost_price=Decimal(str(body.costPrice)),
                sale_price=Decimal(str(body.salePrice)), reorder_level=body.reorderLevel, supplier_id=sup.id if sup else None, stock_qty=0)
    db.add(part)
    db.flush()
    if body.openingStock:
        _move_stock(db, part.id, body.openingStock, "receive", p.id, note="Opening stock")
    audit(db, p.id, "part.created", "part", part.id, f"{part.sku} {part.name}")
    return get_part(db, p, part.id)


def patch_part(db: Session, p: Principal, part_id, patch: dict) -> dict:
    part = _get(db, Part, part_id, "Part", lock=True)
    changes = []
    for field, col, conv in (("name", "name", str), ("category", "category", str), ("unit", "unit", str), ("costPrice", "cost_price", lambda v: Decimal(str(v))),
                             ("salePrice", "sale_price", lambda v: Decimal(str(v))), ("reorderLevel", "reorder_level", int), ("isActive", "is_active", bool)):
        if patch.get(field) is not None and conv(patch[field]) != getattr(part, col):
            changes.append(f"{field} {getattr(part, col)} → {patch[field]}")
            setattr(part, col, conv(patch[field]))
    if "supplierId" in patch:
        sup = _supplier(db, patch["supplierId"])
        part.supplier_id = sup.id if sup else None
        changes.append("supplier changed")
    db.flush()
    if changes:
        audit(db, p.id, "part.updated", "part", part.id, f"{part.sku}: " + ", ".join(changes))
    return get_part(db, p, part.id)


def movements(db: Session, part_id, type_=None, limit=50, offset=0):
    part = _get(db, Part, part_id, "Part")
    bal = func.sum(StockMovement.qty).over(partition_by=StockMovement.part_id, order_by=(StockMovement.created_at, StockMovement.id)).label("bal")
    inner = select(StockMovement.id.label("mid"), bal).where(StockMovement.part_id == part.id).subquery()
    stmt = (select(StockMovement, inner.c.bal).join(inner, inner.c.mid == StockMovement.id)
            .options(joinedload(StockMovement.user), joinedload(StockMovement.job)).order_by(StockMovement.created_at.desc(), StockMovement.id.desc()))
    if type_:
        stmt = stmt.where(StockMovement.type == type_)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = db.execute(stmt.limit(limit).offset(offset)).unique().all()
    return [{"id": str(m.id), "partId": str(m.part_id), "type": m.type, "qty": m.qty, "jobId": str(m.job_id) if m.job_id else None,
             "jobNumber": m.job.number if m.job else None, "user": m.user.name, "note": m.note, "at": _iso(m.created_at), "balanceAfter": int(b)}
            for m, b in rows], total


def receive_stock(db: Session, p: Principal, part_id, body) -> dict:
    sup = _supplier(db, body.supplierId)
    note = " · ".join(x for x in (f"From {sup.name}" if sup else None, body.note) if x) or None
    part = _move_stock(db, part_id, body.qty, "receive", p.id, note=note)
    audit(db, p.id, "stock.received", "part", part.id, f"{part.sku} +{body.qty}")
    return get_part(db, p, part.id)


def adjust_stock(db: Session, p: Principal, part_id, body) -> dict:
    part = _move_stock(db, part_id, body.qty, "adjust", p.id, note=body.reason)
    audit(db, p.id, "stock.adjusted", "part", part.id, f"{part.sku} {body.qty:+d}: {body.reason}")
    return get_part(db, p, part.id)


def suppliers(db: Session) -> list[dict]:
    return [{"id": str(s.id), "name": s.name, "phone": s.phone, "email": s.email} for s in db.scalars(select(Supplier).order_by(Supplier.name)).all()]


def create_supplier(db: Session, p: Principal, body) -> dict:
    if db.scalar(select(Supplier.id).where(func.lower(Supplier.name) == body.name.lower())):
        raise AppError(409, "A supplier with this name already exists.", {"name": "A supplier with this name already exists."})
    s = Supplier(name=body.name, phone=(body.phone or None), email=(body.email or None))
    db.add(s)
    db.flush()
    audit(db, p.id, "supplier.created", "supplier", s.id, s.name)
    return {"id": str(s.id), "name": s.name, "phone": s.phone, "email": s.email}


def reorder_list(db: Session, p: Principal) -> list[dict]:
    """Low-stock parts grouped by supplier, with a suggested order quantity (back up to twice the reorder level)."""
    parts = db.scalars(select(Part).options(joinedload(Part.supplier)).where(Part.is_active.is_(True), Part.stock_qty <= Part.reorder_level)
                       .order_by(Part.name)).all()
    groups: dict = {}
    for part in parts:
        g = groups.setdefault(part.supplier_id, {"supplier": part_view(part, False)["supplier"], "parts": [], "suggestedQty": {}})
        g["parts"].append(part_view(part, p.can(perm.INVENTORY_WRITE)))
        g["suggestedQty"][str(part.id)] = max(part.reorder_level * 2 - part.stock_qty, 1)
    return sorted(groups.values(), key=lambda g: (g["supplier"] is None, (g["supplier"] or {}).get("name", "")))


def reorder_csv(db: Session, p: Principal) -> str:
    import csv
    import io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Supplier", "SKU", "Part", "In stock", "Reorder level", "Suggested order qty", "Unit"])
    for g in reorder_list(db, p):
        for part in g["parts"]:
            w.writerow([(g["supplier"] or {}).get("name", "No supplier"), part["sku"], part["name"], part["stockQty"], part["reorderLevel"],
                        g["suggestedQty"][part["id"]], part["unit"]])
    return buf.getvalue()


def stock_is_consistent(db: Session) -> bool:
    """For tests and the demo: every part's stock_qty equals the sum of its movements."""
    sums = dict(db.execute(select(StockMovement.part_id, func.sum(StockMovement.qty)).group_by(StockMovement.part_id)).all())
    return all(part.stock_qty == int(sums.get(part.id, 0)) for part in db.scalars(select(Part)).all())


# ------------------------------------------------------------------ jobs
def _restricted(p: Principal) -> bool:
    """A user who may read only their own jobs (the Mechanic)."""
    return not p.can(perm.JOBS_READ_ALL)


def _need(p: Principal, code: str) -> None:
    if not p.can(code):
        raise AppError(403, f"Your role ({p.role}) cannot do this: {perm.LABELS[code]}.", {"permission": code})


def _job_stmt():
    return select(Job).options(joinedload(Job.vehicle).joinedload(Vehicle.customer), joinedload(Job.mechanic), selectinload(Job.lines))


def view(job: Job) -> dict:
    lines = sorted(job.lines, key=lambda l: l.created_at)
    paid_on = _local_date(job.paid_at)
    late = totals.days_late(job.status, job.promised_date)
    return {
        "id": str(job.id), "number": job.number, "vehicleId": str(job.vehicle_id), "complaint": job.complaint, "status": job.status,
        "priority": job.priority, "promisedDate": job.promised_date.isoformat(), "mechanicId": str(job.mechanic_id) if job.mechanic_id else None,
        "paymentMethod": job.payment_method, "paidAt": paid_on, "bay": job.bay, "partsWaiting": job.parts_waiting, "issues": job.issues or {},
        "version": job.version,
        "vehicle": {"id": str(job.vehicle.id), "customerId": str(job.vehicle.customer_id), "registration": job.vehicle.registration,
                    "make": job.vehicle.make, "model": job.vehicle.model, "year": job.vehicle.year},
        "customer": {"id": str(job.vehicle.customer.id), "name": job.vehicle.customer.name, "phone": job.vehicle.customer.phone},
        "mechanic": {"id": str(job.mechanic.id), "name": job.mechanic.name} if job.mechanic else None,
        "lines": [{"id": str(l.id), "jobId": str(l.job_id), "serviceId": None if l.part_id else next((x["id"] for x in SERVICES if x["name"] == l.description), None), "partId": str(l.part_id) if l.part_id else None,
                   "description": l.description, "qty": l.qty, "unitPrice": _f(l.unit_price), "amount": _f(totals.line_total(l.qty, l.unit_price))} for l in lines],
        "subtotal": _f(totals.subtotal(lines)), "gst": _f(totals.gst(lines)), "total": _f(totals.total(lines)),
        "paid": job.paid_at is not None, "overdue": late > 0, "daysLate": late, "unpaid": totals.is_unpaid(job.status, job.paid_at),
    }


def _load(db: Session, job_id, p: Principal | None = None, lock: bool = False) -> Job:
    jid = _uuid(job_id, "Job")
    if lock:   # lock only the job row, then load the rest of it
        db.execute(select(Job.id).where(Job.id == jid).with_for_update())
    job = db.scalar(_job_stmt().where(Job.id == jid).execution_options(populate_existing=True))
    if job is None:
        raise AppError(404, "Job not found.")
    if p is not None and _restricted(p) and job.mechanic_id != p.id:
        raise AppError(403, "That job is not assigned to you.")
    return job


def _check(job: Job, expected) -> None:
    if expected is not None and expected != job.version:
        raise AppError(409, "This job was changed by someone else. Reload and try again.")


def _touch(job: Job) -> None:
    job.version += 1


def idempotent(db: Session, scope: str, key, fn, load):
    """Same Idempotency-Key twice returns the first result instead of doing the work again. Returns (result, replayed)."""
    if not key:
        return fn(), False
    k = f"{scope}:{key}"[:160]
    existing = db.get(IdempotencyKey, k)
    if existing:
        return load(existing.entity_id), True
    result = fn()
    db.add(IdempotencyKey(key=k, entity_id=uuid.UUID(result["id"])))
    db.flush()
    return result, False


def get_job(db: Session, p: Principal, job_id) -> dict:
    return view(_load(db, job_id, p))


def list_jobs(db: Session, p: Principal, status=None, q=None, priority=None, mechanic_id=None, overdue=None, unpaid=None,
              sort="number", order="asc", limit=100, offset=0):
    if status is not None and status not in STATUSES:
        raise AppError(422, "Unknown status.", {"status": "Use one of: " + ", ".join(STATUSES)})
    stmt = _job_stmt().join(Job.vehicle).join(Vehicle.customer)
    if _restricted(p):
        stmt = stmt.where(Job.mechanic_id == p.id)          # the own-jobs rule lives in the query, not the UI
    if status:
        stmt = stmt.where(Job.status == status)
    if priority:
        stmt = stmt.where(Job.priority == priority)
    if mechanic_id:
        stmt = stmt.where(Job.mechanic_id == _uuid(mechanic_id, "Mechanic"))
    today = date.today()
    late = (Job.status != "Delivered") & (Job.promised_date < today)
    owed = Job.status.in_(("Ready", "Delivered")) & Job.paid_at.is_(None)
    if overdue is not None:
        stmt = stmt.where(late if overdue else ~late)
    if unpaid is not None:
        stmt = stmt.where(owed if unpaid else ~owed)
    if q and q.strip():
        like = f"%{_escape(q)}%"
        stmt = stmt.outerjoin(User, User.id == Job.mechanic_id).where(or_(
            Vehicle.registration.ilike(like, escape="\\"), Customer.name.ilike(like, escape="\\"), User.name.ilike(like, escape="\\"), Job.number.ilike(like, escape="\\")))
    rank = case(*[(Job.priority == k, v) for k, v in PRIORITY_RANK.items()], else_=1)
    col = {"number": func.cast(func.substr(Job.number, 4), Integer_), "promisedDate": Job.promised_date, "priority": rank}[sort]
    stmt = stmt.order_by(col.desc() if order == "desc" else col.asc(), Job.id)
    rows, total = _paged(db, stmt, limit, offset)
    return [view(j) for j in rows], total


def create_job(db: Session, p: Principal, body) -> dict:
    customer = db.scalar(select(Customer).where(Customer.phone == body.customer.phone))
    if customer is None:
        customer = Customer(name=body.customer.name, phone=body.customer.phone)
        db.add(customer)
        db.flush()
    vehicle = db.scalar(select(Vehicle).where(Vehicle.registration == body.vehicle.registration))
    if vehicle is None:
        vehicle = Vehicle(customer_id=customer.id, **body.vehicle.model_dump())
        db.add(vehicle)
        db.flush()
    number = f"GD-{db.scalar(text('SELECT nextval(:seq)'), {'seq': 'job_number_seq'})}"   # a sequence: unique even under concurrent requests
    job = Job(number=number, vehicle_id=vehicle.id, complaint=body.complaint, priority=body.priority, promised_date=body.promisedDate,
              issues=body.issues, created_by=p.id)
    db.add(job)
    db.flush()
    _log(db, job, p.id, "created", f"{vehicle.registration} · {body.complaint}")
    audit(db, p.id, "job.created", "job", job.id, number)
    return view(_load(db, job.id))


def _bay_conflict(db: Session, job: Job, bay) -> None:
    try:
        with db.begin_nested():            # a savepoint: the unique index is the final referee if two requests race
            job.bay = bay
            db.flush()
    except IntegrityError:
        job.bay = None
        raise AppError(409, f"Bay {bay} is already taken." if bay else "All six bays are busy. Finish a job to free one.")


def _used_bays(db: Session, except_id) -> set:
    return set(db.scalars(select(Job.bay).where(Job.status == "In progress", Job.bay.is_not(None), Job.id != except_id)).all())


def _move(db: Session, job: Job, new: str) -> None:
    if new == "Delivered" and job.paid_at is None:
        raise AppError(409, "Record payment before handing the car over.")
    job.status = new
    if new == "In progress":
        if job.bay is None:
            free = [b for b in range(1, BAYS + 1) if b not in _used_bays(db, job.id)]
            if not free:
                raise AppError(409, "All six bays are busy. Finish a job to free one.")
            _bay_conflict(db, job, free[0])
    else:
        job.bay = None


def patch_job(db: Session, p: Principal, job_id, patch: dict, expected=None) -> dict:
    job = _load(db, job_id, p, lock=True)
    _check(job, expected)
    if job.paid_at and set(patch) - {"status"}:
        raise AppError(409, "Paid jobs are read-only.")
    # Permissions, by code: status, assignment and "everything else" are three different permissions.
    if patch.get("status") is not None:
        _need(p, perm.JOBS_STATUS)
        if _restricted(p) and not (job.status == "In progress" and patch["status"] == "Ready"):
            raise AppError(403, "You can only move your own jobs from In progress to Ready.")
    if "mechanicId" in patch:
        _need(p, perm.JOBS_ASSIGN)
    if set(patch) - {"status", "mechanicId"}:
        _need(p, perm.JOBS_WRITE)
    mech = None
    if patch.get("mechanicId"):
        mech = db.scalar(select(User).join(Role).where(User.id == _uuid(patch["mechanicId"], "Mechanic"), Role.name == "Mechanic", User.is_active.is_(True)))
        if mech is None:
            raise AppError(422, "Unknown mechanic.", {"mechanicId": "Unknown mechanic."})
    if patch.get("status") and patch["status"] != job.status:
        old = job.status
        _move(db, job, patch["status"])
        _log(db, job, p.id, "status", f"{old} → {job.status}")
    if "mechanicId" in patch and (mech.id if mech else None) != job.mechanic_id:
        job.mechanic_id = mech.id if mech else None
        _log(db, job, p.id, "mechanic", mech.name if mech else "Unassigned")
    for key, col in (("priority", "priority"), ("partsWaiting", "parts_waiting"), ("issues", "issues")):
        if patch.get(key) is not None and patch[key] != getattr(job, col):
            setattr(job, col, patch[key])
            _log(db, job, p.id, key, patch[key] if key != "issues" else f"{len(patch[key])} flagged")
    if patch.get("promisedDate") is not None and patch["promisedDate"] != job.promised_date:
        job.promised_date = patch["promisedDate"]
        _log(db, job, p.id, "promisedDate", job.promised_date.isoformat())
    if patch.get("bay") is not None and patch["bay"] != job.bay:
        if job.status != "In progress":
            raise AppError(409, "Only a car in progress can hold a bay.")
        if not 1 <= patch["bay"] <= BAYS:
            raise AppError(422, "Bay must be 1 to 6.", {"bay": "Bay must be 1 to 6."})
        _bay_conflict(db, job, patch["bay"])
        _log(db, job, p.id, "bay", patch["bay"])
    _touch(job)
    db.flush()
    return view(_load(db, job.id))


def add_line(db: Session, p: Principal, job_id, body, expected=None) -> dict:
    _need(p, perm.LINES_WRITE)
    job = _load(db, job_id, p, lock=True)
    _check(job, expected)
    if job.paid_at:
        raise AppError(409, "Paid jobs are read-only.")
    if bool(body.serviceId) == bool(body.partId):
        raise AppError(422, "Choose either a service or a part.", {"serviceId": "Choose either a service or a part."})
    if body.partId:
        part = _move_stock(db, body.partId, -body.qty, "issue", p.id, job_id=job.id, note=f"Used on {job.number}")   # stock moves in this transaction
        if not part.is_active:
            raise AppError(409, f"{part.name} is no longer sold.")
        line = JobLine(job_id=job.id, part_id=part.id, description=f"Part: {part.name}", qty=body.qty, unit_price=part.sale_price)  # price snapshot
    else:
        if _restricted(p):
            raise AppError(403, "Mechanics can add part lines only.")
        svc = next((s for s in SERVICES if s["id"] == body.serviceId), None)
        if svc is None:
            raise AppError(404, "Service not found.")
        line = JobLine(job_id=job.id, description=svc["name"], qty=body.qty, unit_price=Decimal(svc["price"]))
    db.add(line)
    _log(db, job, p.id, "line_added", f"{line.description} × {body.qty}")
    _touch(job)
    db.flush()
    return view(_load(db, job.id))


def remove_line(db: Session, p: Principal, job_id, line_id, expected=None) -> dict:
    _need(p, perm.LINES_WRITE)
    job = _load(db, job_id, p, lock=True)
    _check(job, expected)
    if job.paid_at:
        raise AppError(409, "Paid jobs are read-only.")
    line = next((l for l in job.lines if str(l.id) == str(line_id)), None)
    if line is None:
        raise AppError(404, "Line not found.")
    if _restricted(p) and not line.part_id:
        raise AppError(403, "Mechanics can remove part lines only.")
    if line.part_id:
        _move_stock(db, line.part_id, line.qty, "return", p.id, job_id=job.id, note=f"Removed from {job.number}")   # stock comes back
    _log(db, job, p.id, "line_removed", f"{line.description} × {line.qty}")
    db.delete(line)
    _touch(job)
    db.flush()
    return view(_load(db, job.id))


def pay(db: Session, p: Principal, job_id, method: str, expected=None) -> dict:
    job = _load(db, job_id, p, lock=True)
    _check(job, expected)
    if job.paid_at:
        raise AppError(409, "This job is already paid.")
    if not job.lines:
        raise AppError(409, "Add at least one line before taking payment.")
    job.payment_method, job.paid_at = method, datetime.now(timezone.utc)
    _touch(job)
    amount = totals.total(job.lines)
    _log(db, job, p.id, "paid", f"{method} · ₹{amount}")
    audit(db, p.id, "payment.taken", "job", job.id, f"{job.number} {method} ₹{amount}")
    db.flush()
    return view(_load(db, job.id))


def job_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Job))


# ------------------------------------------------------------------ lookups, history, dashboard
def services(db: Session) -> list[dict]:
    out = [{**s, "kind": "service", "stock": None, "lowStock": False} for s in SERVICES]
    for part in db.scalars(select(Part).where(Part.is_active.is_(True)).order_by(Part.name)).all():
        out.append({"id": str(part.id), "name": f"Part: {part.name}", "price": _f(part.sale_price), "kind": "part", "stock": part.stock_qty, "lowStock": low(part)})
    return out


def customers(db: Session) -> list[dict]:
    rows = db.scalars(select(Customer).options(selectinload(Customer.vehicles).selectinload(Vehicle.jobs)).order_by(Customer.name)).all()
    return [{"id": str(c.id), "name": c.name, "phone": c.phone, "vehicles": [
        {"id": str(v.id), "customerId": str(c.id), "registration": v.registration, "make": v.make, "model": v.model, "year": v.year,
         "jobs": [{"id": str(j.id), "number": j.number, "complaint": j.complaint, "promisedDate": j.promised_date.isoformat(), "status": j.status}
                  for j in sorted(v.jobs, key=lambda j: j.number)]} for v in c.vehicles]} for c in rows]


def _event(e: JobEvent) -> dict:
    return {"id": str(e.id), "jobId": str(e.job_id), "jobNumber": e.job.number, "at": _iso(e.created_at), "actor": e.user.name, "action": e.action, "detail": e.detail}


def history(db: Session, p: Principal, job_id) -> list[dict]:
    job = _load(db, job_id, p)
    rows = db.scalars(select(JobEvent).options(joinedload(JobEvent.job), joinedload(JobEvent.user)).where(JobEvent.job_id == job.id)
                      .order_by(JobEvent.created_at.desc(), JobEvent.id)).all()
    return [_event(e) for e in rows]


def activity(db: Session, limit=10) -> list[dict]:
    rows = db.scalars(select(JobEvent).options(joinedload(JobEvent.job), joinedload(JobEvent.user)).order_by(JobEvent.created_at.desc()).limit(limit)).all()
    return [_event(e) for e in rows]


def _all_views(db: Session) -> list[dict]:
    return [view(j) for j in db.scalars(_job_stmt().order_by(Job.number)).unique().all()]


def revenue(db: Session, days=7) -> list[dict]:
    today = date.today()
    views = [v for v in _all_views(db) if v["paidAt"]]
    out = []
    for k in range(days - 1, -1, -1):
        d = today - timedelta(days=k)
        paid = [v for v in views if v["paidAt"] == d.isoformat()]
        out.append({"date": d.isoformat(), "label": "Today" if k == 0 else d.strftime("%a"), "revenue": round(sum(v["total"] for v in paid), 2), "jobs": len(paid)})
    return out


def dashboard(db: Session) -> dict:
    views = _all_views(db)
    open_ = [v for v in views if v["status"] != "Delivered"]
    overdue = sorted([v for v in views if v["overdue"]], key=lambda v: -v["daysLate"])
    unpaid = [v for v in views if v["unpaid"]]
    outstanding = round(sum(v["total"] for v in unpaid), 2)
    paid_val = round(sum(v["total"] for v in views if v["paid"]), 2)
    billed = paid_val + outstanding
    today = date.today()
    used = len({v["bay"] for v in views if v["status"] == "In progress" and v["bay"]})
    due = [{"label": "Today" if k == 0 else (today + timedelta(days=k)).strftime("%a"),
            "count": sum(1 for v in open_ if v["promisedDate"] == (today + timedelta(days=k)).isoformat())} for k in range(7)]
    return {
        "counts": {s: sum(1 for v in views if v["status"] == s) for s in STATUSES}, "inGarage": len(open_), "overdue": overdue, "unpaid": unpaid,
        "outstanding": outstanding, "collectedToday": round(sum(v["total"] for v in views if v["paidAt"] == today.isoformat()), 2),
        "collectionRate": round(paid_val / billed * 100) if billed else 100,
        "onTimeRate": round((len(open_) - len(overdue)) / len(open_) * 100) if open_ else 100,
        "bayUtilisation": round(used / BAYS * 100), "waitingParts": sum(1 for v in open_ if v["partsWaiting"]), "dueByDay": due,
        "workload": [{"mechanic": m, "open": sum(1 for v in open_ if v["mechanicId"] == m["id"])} for m in mechanics(db)],
    }


# ------------------------------------------------------------------ editable role permissions (P13)
def set_role_permissions(db: Session, actor: Principal, role_id, codes: list[str]) -> dict:
    role = _get(db, Role, role_id, "Role", lock=True)
    unknown = sorted(set(codes) - set(perm.ALL))
    if unknown:
        raise AppError(422, "Unknown permission: " + ", ".join(unknown), {"permissions": "Unknown permission: " + ", ".join(unknown)})
    if role.name == "Owner" and perm.USERS_MANAGE not in codes:
        raise AppError(409, "The Owner role must keep 'Manage users', or nobody could fix permissions again.")
    have = {c: p for c, p in db.execute(select(Permission.code, Permission.id)).all()}
    current = set(db.scalars(select(Permission.code).join(RolePermission, RolePermission.permission_id == Permission.id).where(RolePermission.role_id == role.id)).all())
    wanted = set(codes)
    for code in current - wanted:
        db.execute(RolePermission.__table__.delete().where(RolePermission.role_id == role.id, RolePermission.permission_id == have[code]))
    for code in wanted - current:
        db.add(RolePermission(role_id=role.id, permission_id=have[code]))
    db.flush()
    if current != wanted:
        audit(db, actor.id, "role.permissions_changed", "role", role.id,
              f"{role.name}: " + ", ".join([f"+{c}" for c in sorted(wanted - current)] + [f"-{c}" for c in sorted(current - wanted)]))
    return next(r for r in roles(db) if r["id"] == str(role.id))


# ------------------------------------------------------------------ purchase orders (P12)
def _po_stmt():
    return select(PurchaseOrder).options(joinedload(PurchaseOrder.supplier), joinedload(PurchaseOrder.creator), selectinload(PurchaseOrder.lines).joinedload(PurchaseOrderLine.part))


def po_view(po: PurchaseOrder) -> dict:
    lines = [{"id": str(l.id), "partId": str(l.part_id), "sku": l.part.sku, "partName": l.part.name, "unit": l.part.unit, "qtyOrdered": l.qty_ordered,
              "qtyReceived": l.qty_received, "unitCost": _f(l.unit_cost), "amount": _f(totals.line_total(l.qty_ordered, l.unit_cost))} for l in po.lines]
    s = po.supplier
    return {"id": str(po.id), "number": po.number, "status": po.status, "note": po.note, "supplier": {"id": str(s.id), "name": s.name, "phone": s.phone, "email": s.email},
            "createdBy": po.creator.name, "createdAt": _iso(po.created_at), "orderedAt": _iso(po.ordered_at), "receivedAt": _iso(po.received_at),
            "total": round(sum(l["amount"] for l in lines), 2), "lines": lines}


def _po(db: Session, po_id, lock=False) -> PurchaseOrder:
    pid = _uuid(po_id, "Purchase order")
    if lock:
        db.execute(select(PurchaseOrder.id).where(PurchaseOrder.id == pid).with_for_update())
    po = db.scalar(_po_stmt().where(PurchaseOrder.id == pid).execution_options(populate_existing=True))
    if po is None:
        raise AppError(404, "Purchase order not found.")
    return po


def list_pos(db: Session, status=None, limit=50, offset=0):
    stmt = _po_stmt().order_by(PurchaseOrder.created_at.desc(), PurchaseOrder.id)
    if status:
        stmt = stmt.where(PurchaseOrder.status == status)
    rows, total = _paged(db, stmt, limit, offset)
    return [po_view(p) for p in rows], total


def get_po(db: Session, po_id) -> dict:
    return po_view(_po(db, po_id))


def create_po(db: Session, p: Principal, body) -> dict:
    sup = _supplier(db, body.supplierId)
    ids = [_uuid(l.partId, "Part") for l in body.lines]
    if len(set(ids)) != len(ids):
        raise AppError(422, "Each part can appear once.", {"lines": "Each part can appear once."})
    parts = {x.id: x for x in db.scalars(select(Part).where(Part.id.in_(ids))).all()}
    for i in ids:
        if i not in parts or not parts[i].is_active:
            raise AppError(422, "A part on this order is unknown or no longer sold.", {"lines": "A part on this order is unknown or no longer sold."})
    number = f"PO-{db.scalar(text('SELECT nextval(:s)'), {'s': 'po_number_seq'})}"
    po = PurchaseOrder(number=number, supplier_id=sup.id, note=(body.note or None), created_by=p.id)
    db.add(po)
    db.flush()
    for l, i in zip(body.lines, ids):
        db.add(PurchaseOrderLine(po_id=po.id, part_id=i, qty_ordered=l.qty, unit_cost=parts[i].cost_price, created_at=NOW))
    db.flush()
    audit(db, p.id, "po.created", "purchase_order", po.id, f"{number} to {sup.name}, {len(ids)} lines")
    return po_view(_po(db, po.id))


def order_po(db: Session, p: Principal, po_id) -> dict:
    po = _po(db, po_id, lock=True)
    if po.status != "Draft":
        raise AppError(409, f"This order is already {po.status.lower()}.")
    po.status, po.ordered_at = "Ordered", datetime.now(timezone.utc)
    db.flush()
    audit(db, p.id, "po.ordered", "purchase_order", po.id, po.number)
    return po_view(_po(db, po.id))


def receive_po(db: Session, p: Principal, po_id, body) -> dict:
    po = _po(db, po_id, lock=True)
    if po.status != "Ordered":
        raise AppError(409, "Mark the order as ordered first." if po.status == "Draft" else f"This order is {po.status.lower()}, so nothing more can be received.")
    by_id = {str(l.id): l for l in po.lines}
    seen = set()
    for r in body.lines:
        line = by_id.get(str(r.lineId))
        if line is None or r.lineId in seen:
            raise AppError(422, "Unknown or repeated order line.", {"lines": "Unknown or repeated order line."})
        seen.add(r.lineId)
        left = line.qty_ordered - line.qty_received
        if r.qty > left:
            msg = f"Only {left} {line.part.unit} still to receive for {line.part.name}."
            raise AppError(409, msg, {"lines": msg})
    for r in body.lines:
        line = by_id[str(r.lineId)]
        _move_stock(db, line.part_id, r.qty, "receive", p.id, note=f"Received against {po.number} from {po.supplier.name}")
        line.qty_received += r.qty
    if all(l.qty_received == l.qty_ordered for l in po.lines):
        po.status, po.received_at = "Received", datetime.now(timezone.utc)
    db.flush()
    audit(db, p.id, "po.received", "purchase_order", po.id, f"{po.number}: " + ", ".join(f"{by_id[r.lineId].part.sku} +{r.qty}" for r in body.lines))
    return po_view(_po(db, po.id))


def cancel_po(db: Session, p: Principal, po_id) -> dict:
    po = _po(db, po_id, lock=True)
    if po.status not in ("Draft", "Ordered") or any(l.qty_received for l in po.lines):
        raise AppError(409, "This order cannot be cancelled: it is closed or stock was already received.")
    po.status = "Cancelled"
    db.flush()
    audit(db, p.id, "po.cancelled", "purchase_order", po.id, po.number)
    return po_view(_po(db, po.id))


# ------------------------------------------------------------------ appointments (P14)
def _appt_view(a: Appointment) -> dict:
    return {"id": str(a.id), "customerName": a.customer_name, "phone": a.phone, "registration": a.registration, "make": a.make, "model": a.model, "year": a.year,
            "complaint": a.complaint, "scheduledAt": _iso(a.scheduled_at), "status": a.status, "jobId": str(a.job_id) if a.job_id else None,
            "jobNumber": a.job.number if a.job else None}


def _capacity(db: Session, when: datetime, except_id=None) -> None:
    """The garage has six bays, so at most six bookings can start in the same hour."""
    start = when.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    stmt = select(func.count()).select_from(Appointment).where(Appointment.scheduled_at >= start, Appointment.scheduled_at < start + timedelta(hours=1),
                                                                Appointment.status.in_(("Booked", "Arrived")))
    if except_id:
        stmt = stmt.where(Appointment.id != except_id)
    if db.scalar(stmt) >= BAYS:
        raise AppError(409, "That hour is fully booked. Pick another time.", {"scheduledAt": "That hour is fully booked. Pick another time."})


def _future(when: datetime) -> None:
    if when.tzinfo is None:
        raise AppError(422, "Include a time zone.", {"scheduledAt": "Include a time zone."})
    if when <= datetime.now(timezone.utc):
        raise AppError(422, "Pick a time in the future.", {"scheduledAt": "Pick a time in the future."})


def create_appointment(db: Session, p: Principal, body) -> dict:
    _future(body.scheduledAt)
    db.execute(text("SELECT pg_advisory_xact_lock(7001)"))      # two people booking the last slot at once: one waits, then sees it is full
    _capacity(db, body.scheduledAt)
    a = Appointment(customer_name=body.customerName, phone=body.phone, registration=body.registration, make=body.make, model=body.model, year=body.year,
                    complaint=body.complaint, scheduled_at=body.scheduledAt, created_by=p.id)
    db.add(a)
    db.flush()
    audit(db, p.id, "appointment.created", "appointment", a.id, f"{a.registration} at {_iso(a.scheduled_at)}")
    return _appt_view(db.scalar(select(Appointment).options(joinedload(Appointment.job)).where(Appointment.id == a.id)))


def list_appointments(db: Session, day=None, status=None, limit=100, offset=0):
    stmt = select(Appointment).options(joinedload(Appointment.job)).order_by(Appointment.scheduled_at, Appointment.id)
    if day:
        start = datetime.combine(day, datetime.min.time()).astimezone()      # the server's local day
        stmt = stmt.where(Appointment.scheduled_at >= start, Appointment.scheduled_at < start + timedelta(days=1))
    else:
        stmt = stmt.where(Appointment.scheduled_at >= datetime.now(timezone.utc) - timedelta(hours=12))
    if status:
        stmt = stmt.where(Appointment.status == status)
    rows, total = _paged(db, stmt, limit, offset)
    return [_appt_view(a) for a in rows], total


def _appt(db: Session, appt_id) -> Appointment:
    aid = _uuid(appt_id, "Appointment")
    db.execute(select(Appointment.id).where(Appointment.id == aid).with_for_update())
    a = db.scalar(select(Appointment).options(joinedload(Appointment.job)).where(Appointment.id == aid).execution_options(populate_existing=True))
    if a is None:
        raise AppError(404, "Appointment not found.")
    return a


def patch_appointment(db: Session, p: Principal, appt_id, patch: dict) -> dict:
    a = _appt(db, appt_id)
    if a.status != "Booked":
        raise AppError(409, f"This appointment is {a.status.lower()} and cannot be changed.")
    if patch.get("scheduledAt") is not None:
        _future(patch["scheduledAt"])
        db.execute(text("SELECT pg_advisory_xact_lock(7001)"))
        _capacity(db, patch["scheduledAt"], a.id)
        a.scheduled_at = patch["scheduledAt"]
        audit(db, p.id, "appointment.rescheduled", "appointment", a.id, _iso(a.scheduled_at))
    if patch.get("status"):
        a.status = patch["status"]
        audit(db, p.id, f"appointment.{a.status.lower()}", "appointment", a.id, a.registration)
    db.flush()
    return _appt_view(a)


def check_in(db: Session, p: Principal, appt_id) -> dict:
    """The car has arrived: create the job card from the booking and link them."""
    import schemas
    a = _appt(db, appt_id)
    if a.status != "Booked":
        raise AppError(409, f"This appointment is {a.status.lower()}, so it cannot be checked in.")
    body = schemas.JobCreate(customer=schemas.CustomerIn(name=a.customer_name, phone=a.phone),
                             vehicle=schemas.VehicleIn(registration=a.registration, make=a.make, model=a.model, year=a.year),
                             complaint=a.complaint, promisedDate=date.today() + timedelta(days=2))
    job = create_job(db, p, body)
    a.status, a.job_id = "Arrived", uuid.UUID(job["id"])
    db.flush()
    audit(db, p.id, "appointment.arrived", "appointment", a.id, f"{a.registration} → {job['number']}")
    return _appt_view(_appt(db, a.id))


# ------------------------------------------------------------------ reports (P14)
def reports_overview(db: Session, days: int = 30) -> dict:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    paid = db.scalars(_job_stmt().where(Job.paid_at >= since).order_by(Job.paid_at)).unique().all()
    items: dict = {}
    mech: dict = {}
    for j in paid:
        for l in j.lines:
            e = items.setdefault(l.description, [0, Decimal(0)])
            e[0] += l.qty
            e[1] += totals.line_total(l.qty, l.unit_price)
        m = mech.setdefault(j.mechanic.name if j.mechanic else "Unassigned", [0, Decimal(0)])
        m[0] += 1
        m[1] += totals.total(j.lines)
    turn = [(j.paid_at - j.created_at).total_seconds() / 86400 for j in paid]
    all_jobs = db.execute(select(Job.status, func.count()).group_by(Job.status)).all()
    return {"days": days, "revenue": _f(sum((totals.total(j.lines) for j in paid), Decimal(0))), "jobsPaid": len(paid),
            "avgTurnaroundDays": round(sum(turn) / len(turn), 1) if turn else 0.0,
            "topItems": [{"description": k, "qty": v[0], "revenue": _f(v[1])} for k, v in sorted(items.items(), key=lambda kv: -kv[1][1])[:8]],
            "byMechanic": [{"mechanic": k, "jobsDone": v[0], "revenue": _f(v[1])} for k, v in sorted(mech.items(), key=lambda kv: -kv[1][1])],
            "byStatus": {s: dict(all_jobs).get(s, 0) for s in STATUSES},
            "lowStockParts": db.scalar(select(func.count()).select_from(Part).where(Part.is_active.is_(True), Part.stock_qty <= Part.reorder_level))}
