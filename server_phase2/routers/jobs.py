from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Response

import permissions as perm
import schemas
import store
from database import DB
from deps import expected_version, idem_key, require

router = APIRouter(prefix="/api/jobs", tags=["jobs"])
READ = require(perm.JOBS_READ_ALL, perm.JOBS_READ_OWN)


@router.get("", response_model=list[schemas.JobOut])
def list_jobs(
    response: Response, db: DB, p=Depends(READ),
    status: Optional[str] = None, q: Optional[str] = None, priority: Optional[schemas.Priority] = None,
    mechanicId: Optional[str] = None, overdue: Optional[bool] = None, unpaid: Optional[bool] = None,
    sort: Literal["number", "promisedDate", "priority"] = "number", order: Literal["asc", "desc"] = "asc",
    limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
):
    rows, total = store.list_jobs(db, p, status, q, priority, mechanicId, overdue, unpaid, sort, order, limit, offset)
    response.headers["X-Total-Count"] = str(total)
    return rows


@router.post("", status_code=201, response_model=schemas.JobOut)
def create_job(body: schemas.JobCreate, response: Response, db: DB, p=Depends(require(perm.JOBS_WRITE)), key: Optional[str] = Depends(idem_key)):
    job, replay = store.idempotent(db, f"create:{p.id}", key, lambda: store.create_job(db, p, body), lambda i: store.view(store._load(db, i)))
    if replay:
        response.headers["Idempotent-Replay"] = "true"
    return job


@router.get("/{job_id}", response_model=schemas.JobOut)
def get_job(job_id: str, db: DB, p=Depends(READ)):
    return store.get_job(db, p, job_id)


@router.get("/{job_id}/history", response_model=list[schemas.EventOut])
def history(job_id: str, db: DB, p=Depends(READ)):
    return store.history(db, p, job_id)


@router.patch("/{job_id}", response_model=schemas.JobOut)
def patch_job(job_id: str, body: schemas.JobPatch, db: DB, p=Depends(require(perm.JOBS_STATUS, perm.JOBS_WRITE, perm.JOBS_ASSIGN)),
              version: Optional[int] = Depends(expected_version)):
    return store.patch_job(db, p, job_id, body.model_dump(exclude_unset=True), version)


@router.post("/{job_id}/lines", status_code=201, response_model=schemas.JobOut)
def add_line(job_id: str, body: schemas.LineIn, db: DB, p=Depends(require(perm.LINES_WRITE)), version: Optional[int] = Depends(expected_version)):
    return store.add_line(db, p, job_id, body, version)


@router.delete("/{job_id}/lines/{line_id}", response_model=schemas.JobOut)
def remove_line(job_id: str, line_id: str, db: DB, p=Depends(require(perm.LINES_WRITE)), version: Optional[int] = Depends(expected_version)):
    return store.remove_line(db, p, job_id, line_id, version)


@router.post("/{job_id}/pay", response_model=schemas.JobOut)
def pay(job_id: str, body: schemas.PayIn, response: Response, db: DB, p=Depends(require(perm.PAYMENTS_WRITE)),
        version: Optional[int] = Depends(expected_version), key: Optional[str] = Depends(idem_key)):
    job, replay = store.idempotent(db, f"pay:{job_id}", key, lambda: store.pay(db, p, job_id, body.method, version), lambda i: store.view(store._load(db, i)))
    if replay:
        response.headers["Idempotent-Replay"] = "true"
    return job
