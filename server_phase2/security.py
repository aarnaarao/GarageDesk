"""Password hashing (bcrypt) and signed, expiring access tokens (JWT). Never logs or returns a password or hash."""
import uuid
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import bcrypt
import jwt

import config
from errors import AppError


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=config.BCRYPT_ROUNDS)).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


@lru_cache(maxsize=1)
def dummy_hash() -> str:
    """Checked when the email is unknown, so a wrong email and a wrong password take the same time."""
    return hash_password("not-a-real-password")


def create_token(user_id: uuid.UUID) -> str:
    now = datetime.now(timezone.utc)
    claims = {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=config.ACCESS_TOKEN_MINUTES)}
    return jwt.encode(claims, config.require_secret(), algorithm="HS256")


def read_token(token: str) -> uuid.UUID:
    """Returns the user id, or raises 401 for an expired, tampered or malformed token."""
    try:
        claims = jwt.decode(token, config.require_secret(), algorithms=["HS256"], options={"require": ["exp", "sub"]})
        return uuid.UUID(claims["sub"])
    except jwt.ExpiredSignatureError:
        raise AppError(401, "Your session expired. Please log in again.")
    except (jwt.InvalidTokenError, ValueError):
        raise AppError(401, "Please log in to continue.")
