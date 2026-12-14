import hmac
import os

from fastapi import APIRouter, Depends, Request, Response

import schemas
import store
from deps import current_user
from errors import AppError

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _start(user: dict, request: Request, response: Response) -> dict:
    token = store.start_session(user)
    # httpOnly: JavaScript cannot read the cookie, so there is nothing to put in localStorage.
    response.set_cookie("session", token, httponly=True, samesite="lax", max_age=store.SESSION_TTL, path="/", secure=request.url.scheme == "https")
    return {"user": store.user_view(user), "token": token}


@router.post("/signup", status_code=201, response_model=schemas.AuthOut)
def signup(body: schemas.SignupIn, request: Request, response: Response):
    invite = os.getenv("INVITE_CODE", "GARAGE2026")
    if not hmac.compare_digest(body.inviteCode.strip().encode(), invite.encode()):
        raise AppError(403, "That invite code is not valid.", {"inviteCode": "That invite code is not valid."})
    return _start(store.register(body.name, body.email, body.password, body.role), request, response)


@router.post("/login", response_model=schemas.AuthOut)
def login(body: schemas.LoginIn, request: Request, response: Response):
    return _start(store.authenticate(body.email, body.password), request, response)


@router.post("/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get("session")
    if token:
        store.end_session(token)
    response.delete_cookie("session", path="/")
    return {"ok": True}


@router.get("/me", response_model=schemas.UserOut)
def me(user: dict = Depends(current_user)):
    return store.user_view(user)
