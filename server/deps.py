"""Request-level concepts: who you are (a session), what you may do (roles), version checks and idempotency keys."""
from typing import Optional

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

import store
from errors import AppError

bearer = HTTPBearer(auto_error=False, description="Paste the token returned by POST /api/auth/login (the web app uses a cookie instead).")


def current_user(request: Request, creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> dict:
    """401 unless the request carries a valid session: the httpOnly cookie, or a Bearer token (handy in /docs)."""
    token = request.cookies.get("session") or (creds.credentials if creds else None)
    user = store.session_user(token) if token else None
    if not user:
        raise AppError(401, "Please log in to continue.")
    return user


def require(*allowed: str):
    """Role-based access: 403 when you are logged in but your role may not do this."""
    def dep(user: dict = Depends(current_user)) -> dict:
        if user["role"] not in allowed:
            raise AppError(403, f"The {user['role']} role cannot do this.")
        return user
    return dep


def expected_version(if_match: Optional[str] = Header(None)) -> Optional[int]:
    """Optimistic concurrency: the client says which version of the job it saw."""
    if if_match is None:
        return None
    try:
        return int(if_match.strip('"'))
    except ValueError:
        raise AppError(422, "If-Match must be the job version number.", {"If-Match": "Not a number."})


def idem_key(idempotency_key: Optional[str] = Header(None)) -> Optional[str]:
    return idempotency_key
