"""GarageDesk API. Run with ONE worker: `uvicorn main:app --reload` (each extra worker would hold its own copy of the data)."""
import asyncio
import logging
import os
import random
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

import schemas
import store
from errors import AppError
from routers import auth, dashboard, jobs, lookups

log = logging.getLogger("uvicorn.error")
app = FastAPI(title="GarageDesk API", description="Garage job cards, estimates and billing. In-memory data, no database.")
FAIL_RATE = float(os.getenv("FAIL_RATE", "0"))      # e.g. FAIL_RATE=0.2 makes 20% of requests fail
DELAY = os.getenv("SIM_DELAY", "on") != "off"        # SIM_DELAY=off removes the 300-600 ms delay
STARTED = time.time()


def error(status: int, message: str, fields: dict | None = None):
    return JSONResponse(status_code=status, content={"error": {"message": message, "fields": fields or {}}})


async def simulate(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api") and path != "/api/health":
        if DELAY:
            await asyncio.sleep(random.uniform(0.3, 0.6))
        if path != "/api/reset" and not path.startswith("/api/auth") and random.random() < FAIL_RATE:
            return error(503, "Simulated server failure. Please try again.")
    return await call_next(request)


@app.middleware("http")
async def observe(request: Request, call_next):
    """Tracing: every response carries a request id and a timing; every request is logged."""
    rid, start = uuid.uuid4().hex[:8], time.perf_counter()
    response = await simulate(request, call_next)
    ms = (time.perf_counter() - start) * 1000
    response.headers["X-Request-ID"] = rid
    response.headers["X-Process-Time-Ms"] = f"{ms:.0f}"
    if request.url.path.startswith("/api"):
        log.info("%s %s -> %s in %.0f ms (request %s)", request.method, request.url.path, response.status_code, ms, rid)
    return response


@app.exception_handler(AppError)
async def app_error(_: Request, exc: AppError):
    return error(exc.status, exc.message, exc.fields)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    fields: dict = {}
    for e in exc.errors():
        loc = [str(p) for p in e["loc"] if p not in ("body", "query", "header")]
        key = loc[-1] if loc else "body"
        msg = "This field is required." if e["type"] == "missing" else e["msg"].replace("Value error, ", "")
        fields.setdefault(key, msg)
    return error(422, "Please fix the highlighted fields.", fields)


@app.exception_handler(StarletteHTTPException)
async def http_error(_: Request, exc: StarletteHTTPException):
    return error(exc.status_code, "Not found." if exc.status_code == 404 else str(exc.detail))


@app.get("/api/health", response_model=schemas.Health, tags=["ops"])
def health():
    return {"status": "ok", "uptimeSeconds": int(time.time() - STARTED), "jobs": store.job_count(), "failRate": FAIL_RATE, "simulatedDelay": DELAY}


for r in (auth.router, jobs.router, lookups.router, dashboard.router):
    app.include_router(r)
