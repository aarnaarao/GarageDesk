from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Response

import schemas
import store
from deps import current_user, expected_version, idem_key, require
from errors import AppError

router = APIRouter(prefix="/api/jobs", tags=["jobs"], dependencies=[Depends(current_user)])
STAFF = require("Advisor", "Mechanic")


@router.get("", response_model=list[schemas.JobOut])
def list_jobs(
    response: Response,
    status: Optional[str] = None, q: Optional[str] = None, priority: Optional[schemas.Priority] = None,
    mechanicId: Optional[str] = None, overdue: Optional[bool] = None, unpaid: Optional[bool] = None,
    sort: Literal["number", "promisedDate", "priority"] = "number", order: Literal["asc", "desc"] = "asc",
    limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
):
    rows, total = store.list_jobs(status, q, priority, mechanicId, overdue, unpaid, sort, order, limit, offset)
    response.headers["X-Total-Count"] = str(total)
    return rows


@router.post("", status_code=201, response_model=schemas.JobOut)
def create_job(body: schemas.JobCreate, response: Response, user: dict = Depends(require("Advisor")), key: Optional[str] = Depends(idem_key)):
    job, replay = store.idempotent("create", key, lambda: store.create_job(body, user["name"]))
    if replay:
        response.headers["Idempotent-Replay"] = "true"
    return job


@router.get("/{job_id}", response_model=schemas.JobOut)
def get_job(job_id: str):
    return store.get_job(job_id)


@router.get("/{job_id}/history", response_model=list[schemas.EventOut])
def history(job_id: str):
    return store.history(job_id)


@router.patch("/{job_id}", response_model=schemas.JobOut)
def patch_job(job_id: str, body: schemas.JobPatch, user: dict = Depends(STAFF), version: Optional[int] = Depends(expected_version)):
    patch = body.model_dump(exclude_unset=True)
    if patch.get("status") == "Delivered" and user["role"] != "Advisor":
        raise AppError(403, "Only the service advisor can hand a car over.")
    return store.patch_job(job_id, patch, user["name"], version)


@router.post("/{job_id}/lines", status_code=201, response_model=schemas.JobOut)
def add_line(job_id: str, body: schemas.LineIn, user: dict = Depends(STAFF), version: Optional[int] = Depends(expected_version)):
    return store.add_line(job_id, body.serviceId, body.qty, user["name"], version)


@router.delete("/{job_id}/lines/{line_id}", response_model=schemas.JobOut)
def remove_line(job_id: str, line_id: str, user: dict = Depends(STAFF), version: Optional[int] = Depends(expected_version)):
    return store.remove_line(job_id, line_id, user["name"], version)


@router.post("/{job_id}/pay", response_model=schemas.JobOut)
def pay(job_id: str, body: schemas.PayIn, response: Response, user: dict = Depends(require("Advisor")),
        version: Optional[int] = Depends(expected_version), key: Optional[str] = Depends(idem_key)):
    job, replay = store.idempotent(f"pay:{job_id}", key, lambda: store.pay(job_id, body.method, user["name"], version))
    if replay:
        response.headers["Idempotent-Replay"] = "true"
    return job
