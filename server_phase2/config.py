"""Settings come from environment variables (a .env file in development). Secrets are never in the code."""
import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://garagedesk:garagedesk@localhost:5432/garagedesk")
SECRET_KEY = os.getenv("SECRET_KEY", "")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))
BCRYPT_ROUNDS = int(os.getenv("BCRYPT_ROUNDS", "12"))
FAIL_RATE = float(os.getenv("FAIL_RATE", "0"))      # e.g. FAIL_RATE=0.2 makes 20% of requests fail
SIM_DELAY = os.getenv("SIM_DELAY", "on") != "off"    # SIM_DELAY=off removes the 300-600 ms delay

KB_STORAGE_DIR = os.getenv("KB_STORAGE_DIR", "storage/kb")          # uploaded PDFs live here (never commit this folder)
KB_MAX_MB = int(os.getenv("KB_MAX_MB", "50"))                       # upload size limit


def require_secret() -> str:
    if len(SECRET_KEY) < 16 or SECRET_KEY.startswith("change-me"):
        raise RuntimeError("SECRET_KEY is missing or too short. Copy .env.example to .env and set SECRET_KEY to a long random value (see the comment in .env.example).")
    return SECRET_KEY
