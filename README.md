# GarageDesk

Garage management: drop-off → job card → mechanic → estimate → GST invoice → payment, with logins, roles, inventory and an audit log.

- `web/` React 18 + Vite front end (talks to `server_phase2/`).
- `server_phase2/` **FastAPI + PostgreSQL 16 + Alembic**: the Phase 2 back end. See its README for the exact Windows PowerShell steps.
- `server/` the earlier in-memory back end (Phase 1b + cookie login). Kept as a fallback; the current `web/` does not talk to it.
- `e2e/` the automated browser test of the demo script (Playwright). See its README.
- `docs/DESIGN.md` research, flows, tokens, states, accessibility, API contract and decisions (sections 22 and 23 cover Phase 2).
- `docker-compose.yml` PostgreSQL 16 for development.

Quick start: `docker compose up -d db`, then follow `server_phase2/README.md`, then `cd web; npm install; npm run dev`.

Demo logins (development only): ravi@garage.demo / owner123 (Owner), meera@garage.demo / advisor123 (Advisor), imran@garage.demo / mechanic123 (Mechanic).

Deploying: `web/` builds to static files (Vercel, root directory `web`, with a rewrite of all paths to `/index.html`). The API needs a host that can run Python and PostgreSQL (for example Render or Railway); set `SECRET_KEY` and `DATABASE_URL` there, and point the front end's `/api` at it.

## Phase 3A: knowledge base (data and chunking)
Owner-only screen to upload manuals and policies; each PDF is parsed, cleaned and cut into page-numbered chunks (three chunking strategies), with every stage recorded. Setup steps are in `server_phase2/README.md` (the database image changed to include pgvector). What is built, what is yours to do, and the templates for the experiment log and golden questions are in `docs/phase3a/`.
