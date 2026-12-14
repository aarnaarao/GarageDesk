"""Password hashing and session tokens. Pure functions: no data access, no extra packages."""
import hashlib
import hmac
import secrets
from functools import lru_cache

ITERATIONS = 150_000


def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    """PBKDF2-SHA256 with a random salt. We store the salt and the hash, never the password."""
    salt = salt or secrets.token_bytes(16)
    return salt.hex(), hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS).hex()


def verify_password(password: str, salt_hex: str, hash_hex: str) -> bool:
    _, digest = hash_password(password, bytes.fromhex(salt_hex))
    return hmac.compare_digest(digest, hash_hex)  # constant-time comparison


def new_token() -> str:
    return secrets.token_urlsafe(32)


@lru_cache(maxsize=1)
def dummy() -> tuple[str, str]:
    """Checked when the email is unknown, so a wrong email and a wrong password take the same time."""
    return hash_password("not-a-real-password")
