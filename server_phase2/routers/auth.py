from fastapi import APIRouter, Depends

import config
import schemas
import security
import store
from database import DB
from deps import current_user
from permissions import Principal

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=schemas.TokenOut)
def login(body: schemas.LoginIn, db: DB):
    user = store.authenticate(db, body.email, body.password)
    p = store.load_principal(db, user.id)
    return {"user": store.me_view(db, p), "token": security.create_token(user.id), "expiresInMinutes": config.ACCESS_TOKEN_MINUTES}


@router.get("/me", response_model=schemas.MeOut)
def me(db: DB, p: Principal = Depends(current_user)):
    return store.me_view(db, p)


@router.post("/change-password")
def change_password(body: schemas.PasswordIn, db: DB, p: Principal = Depends(current_user)):
    store.change_password(db, p, body.currentPassword, body.newPassword)
    return {"ok": True}
