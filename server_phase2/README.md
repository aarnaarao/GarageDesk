# GarageDesk server, Phase 2 (PostgreSQL, login, roles, inventory)

FastAPI + SQLAlchemy 2 (sync, psycopg 3) + Alembic + PostgreSQL 16. Passwords use bcrypt. Login returns a 60-minute JWT sent as `Authorization: Bearer <token>`.
`store.py` is the only file that touches the database. Every route names one permission from `permissions.py`; the `role_permissions` table says which role holds it.

## Run it (Windows PowerShell, from the project folder that holds `docker-compose.yml`)
```powershell
docker compose up -d db                 # PostgreSQL 16 on localhost:5432
cd server_phase2
py -m venv .venv                         # use Python 3.11 or later if you have it
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env                   # then put a real SECRET_KEY in .env (see the comment inside)
alembic upgrade head                     # builds every table from empty
python seed.py                           # roles, permissions, demo users, parts, suppliers, jobs
uvicorn main:app --reload                # http://127.0.0.1:8000  (API docs: /docs)
```
In a second terminal: `cd web; npm install; npm run dev` and open http://localhost:5173.

Start again from nothing (development only): `python seed.py --reset`.
If your database has an older, partial schema, wipe it once: `docker compose down -v`, then `docker compose up -d db`, then `alembic upgrade head` and `python seed.py`.

**Demo logins (development passwords, change them in any shared environment):**
ravi@garage.demo / owner123 (Owner) · meera@garage.demo / advisor123 (Advisor) · imran@garage.demo / mechanic123 (Mechanic). Also suresh@, deepak@ and farhan@garage.demo, all with mechanic123.

## Phase 3A: knowledge base (new this week)
1. **Switch the database image to one that has pgvector.** `docker-compose.yml` now uses `pgvector/pgvector:pg16` (same PostgreSQL 16, your data volume is kept):
```powershell
docker compose down          # do NOT add -v, that would delete your data
docker compose up -d
```
If PostgreSQL does not run in Docker for you, install the pgvector extension for it instead.
2. Install the new packages and migrate (venv active, in `server_phase2`):
```powershell
pip install -r requirements.txt
alembic upgrade head          # applies 0006: pgvector, documents, ingestion_jobs, chunks, kb.manage
```
3. Restart the API. Log in as the Owner: **Knowledge base** appears in the menu. Try the synthetic PDFs in `kb_samples/`.
4. Optional settings in `.env`: `KB_STORAGE_DIR` (default `storage/kb`, never commit it) and `KB_MAX_MB` (default 50).
5. Experiments: `python kb_experiments/compare_parsers.py <pdf>` and `python kb_experiments/chunk_experiments.py <pdf> --samples 20`. Everything else is in `../docs/phase3a/README.md`.

## Tests (against a real PostgreSQL)
The tests wipe their database, so they use a separate one and refuse to run against a name that does not end in `_test`.
```powershell
docker compose exec db psql -U garagedesk -c "CREATE DATABASE garagedesk_test"
$env:TEST_DATABASE_URL = "postgresql+psycopg://garagedesk:garagedesk@localhost:5432/garagedesk_test"
$env:SECRET_KEY = "any-long-random-string-for-tests-only"
pytest
```
They build the schema with `alembic upgrade head`, re-seed before every test, and cover: login and lockout, 401 vs 403 on every protected route, the permission matrix, the own-jobs rule, deactivated users, the last-active-Owner rule, forced password change, stock issue/return/409, stock equals the sum of movements, a concurrent "last two batteries" race, price snapshots, locked paid jobs, bays, version conflicts and idempotency keys, purchase orders (partial and full receipts), editable role permissions, appointments (six bookings per hour, check-in creates the job once) and reports.

## What is where
`models.py` tables · `migrations/versions/0001–0005` schema history · `schemas.py` request/response shapes · `permissions.py` codes and the role matrix · `deps.py` `current_user` + `require(code)` · `store.py` all data access · `routers/` thin routes · `seed.py` the seed command (there is no reset endpoint) · `tests/`.

## Notes
- Money is `NUMERIC(12,2)` and Python `Decimal`. Timestamps are `timestamptz` (UTC). Ids are UUIDs. Foreign keys are `ON DELETE RESTRICT`. Nothing is hard-deleted.
- Stock only changes inside `store._move_stock`: it locks the part row (`SELECT … FOR UPDATE`), refuses to go below zero, and writes the append-only movement in the same transaction.
- Two cars cannot share a bay: a partial unique index enforces it in the database.
- Job numbers come from a PostgreSQL sequence (`job_number_seq`).
- Phase 1 pagination: list routes send `X-Total-Count`. Dashboard and revenue totals are computed in Python over all jobs (fine at garage scale; move to SQL aggregates if it grows).
- Also built: purchase orders (`/api/purchase-orders`), editable role permissions (`PUT /api/roles/{id}/permissions`, the Owner role always keeps `users.manage`), appointments with check-in (`/api/appointments`) and a reports overview (`/api/reports/overview`).
- Not built: refresh tokens (Tier 2 says they are optional in the brief's table: access tokens only here).
