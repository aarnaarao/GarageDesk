"""Request-level dependencies: who is calling (JWT), what they may do (permission codes), and version checks."""
from typing import Optional

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

import permissions as perm
import security
import store
from database import DB
from errors import AppError
from permissions import Principal

bearer = HTTPBearer(auto_error=False, description="Paste the token returned by POST /api/auth/login.")


def current_user(db: DB, creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> Principal:
    """401 for a missing, expired or tampered token, or when the account was deactivated since the token was issued."""
    if creds is None:
        raise AppError(401, "Please log in to continue.")
    principal = store.load_principal(db, security.read_token(creds.credentials))
    if principal is None:
        raise AppError(401, "Please log in to continue.")
    return principal


def require(*codes: str):
    """403 unless the user holds at least one of these permission codes. Routes name a permission, never a role."""
    def dep(p: Principal = Depends(current_user)) -> Principal:
        if p.must_change:
            raise AppError(403, "Change your temporary password before continuing.", {"permission": "password.change"})
        if not any(c in p.permissions for c in codes):
            raise AppError(403, f"Your role ({p.role}) cannot do this: {perm.LABELS[codes[0]]}.", {"permission": codes[0]})
        return p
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
