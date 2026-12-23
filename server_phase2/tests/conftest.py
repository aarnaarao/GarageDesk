"""Tests run against a REAL PostgreSQL database (TEST_DATABASE_URL), migrated from empty with Alembic, then re-seeded for every test."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_URL = os.getenv("TEST_DATABASE_URL")
if not TEST_URL:
    pytest.exit("Set TEST_DATABASE_URL to an EMPTY test database (never your real one). See README.", returncode=2)
if not TEST_URL.split("?")[0].rstrip("/").endswith("_test"):
    pytest.exit("TEST_DATABASE_URL must point at a database whose name ends in _test: the tests wipe it. Refusing to run.", returncode=2)
os.environ["DATABASE_URL"] = TEST_URL          # must happen before config/database are imported
os.environ["ALEMBIC_URL"] = TEST_URL
os.environ.setdefault("SECRET_KEY", "test_secret_key_for_phase2_tests_only_0123456789")
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["SIM_DELAY"] = "off"
os.environ["FAIL_RATE"] = "0"
import tempfile  # noqa: E402
os.environ["KB_STORAGE_DIR"] = tempfile.mkdtemp(prefix="gd_kb_test_")   # uploaded test PDFs never touch your real storage folder

from fastapi.testclient import TestClient  # noqa: E402

import seed  # noqa: E402
from database import SessionLocal, engine  # noqa: E402
from main import app  # noqa: E402
from sqlalchemy import text  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def migrated():
    """Build the schema from nothing, the way a new developer would: alembic upgrade head."""
    env = {**os.environ}
    subprocess.run([sys.executable, "-m", "alembic", "downgrade", "base"], cwd=ROOT, env=env, check=True)
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT, env=env, check=True)
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def fresh_data(migrated):
    with SessionLocal() as db:
        seed.wipe(db)
        seed.reference_data(db)
        seed.demo_data(db)
        db.commit()


@pytest.fixture()
def client():
    return TestClient(app)


def login(client, email, password):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture()
def owner(client):
    return login(client, "ravi@garage.demo", "owner123")


@pytest.fixture()
def advisor(client):
    return login(client, "meera@garage.demo", "advisor123")


@pytest.fixture()
def mechanic(client):
    return login(client, "imran@garage.demo", "mechanic123")


@pytest.fixture()
def db():
    with SessionLocal() as s:
        yield s
