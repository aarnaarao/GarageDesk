from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Response

import permissions as perm
import schemas
import store
from database import DB
from deps import require

router = APIRouter(prefix="/api", tags=["users"])
ADMIN = Depends(require(perm.USERS_MANAGE))


@router.get("/users", response_model=list[schemas.UserOut], dependencies=[ADMIN])
def list_users(response: Response, db: DB, q: Optional[str] = None, role: Optional[schemas.RoleName] = None, active: Optional[bool] = None,
               sort: Literal["name", "email", "role", "createdAt", "lastLoginAt"] = "name", order: Literal["asc", "desc"] = "asc",
               limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    rows, total = store.list_users(db, q, role, active, sort, order, limit, offset)
    response.headers["X-Total-Count"] = str(total)
    return rows


@router.post("/users", status_code=201, response_model=schemas.UserOut)
def create_user(body: schemas.UserCreate, db: DB, p=Depends(require(perm.USERS_MANAGE))):
    return store.create_user(db, p, body)


@router.patch("/users/{user_id}", response_model=schemas.UserOut)
def patch_user(user_id: str, body: schemas.UserPatch, db: DB, p=Depends(require(perm.USERS_MANAGE))):
    return store.patch_user(db, p, user_id, body.model_dump(exclude_unset=True))


@router.post("/users/{user_id}/reset-password", response_model=schemas.UserOut)
def reset_password(user_id: str, body: schemas.ResetPasswordIn, db: DB, p=Depends(require(perm.USERS_MANAGE))):
    return store.reset_password(db, p, user_id, body.password, body.mustChangePassword)


@router.get("/roles", response_model=list[schemas.RoleOut], dependencies=[ADMIN])
def roles(db: DB):
    return store.roles(db)


@router.get("/mechanics", response_model=list[schemas.MechanicOut], dependencies=[Depends(require(perm.JOBS_ASSIGN))])
def mechanics(db: DB):
    return store.mechanics(db)


@router.get("/audit", response_model=list[schemas.AuditOut], dependencies=[Depends(require(perm.AUDIT_READ))])
def audit(response: Response, db: DB, action: Optional[str] = None, userId: Optional[str] = None, entity: Optional[str] = None, q: Optional[str] = None,
          limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    rows, total = store.list_audit(db, action, userId, entity, q, limit, offset)
    response.headers["X-Total-Count"] = str(total)
    return rows


@router.put("/roles/{role_id}/permissions", response_model=schemas.RoleOut)
def set_permissions(role_id: str, body: schemas.RolePermsIn, db: DB, p=Depends(require(perm.USERS_MANAGE))):
    return store.set_role_permissions(db, p, role_id, body.permissions)


@router.get("/permissions", response_model=dict[str, str], dependencies=[ADMIN])
def permission_labels():
    return perm.LABELS
