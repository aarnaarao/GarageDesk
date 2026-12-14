from datetime import date
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Response

import permissions as perm
import schemas
import store
from database import DB
from deps import require

router = APIRouter(prefix="/api/appointments", tags=["appointments"])
READ = Depends(require(perm.JOBS_READ_ALL))
WRITE = require(perm.JOBS_WRITE)


@router.get("", response_model=list[schemas.AppointmentOut], dependencies=[READ])
def list_appointments(response: Response, db: DB, day: Optional[date] = None, status: Optional[Literal["Booked", "Arrived", "Cancelled", "No-show"]] = None,
                      limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0)):
    rows, total = store.list_appointments(db, day, status, limit, offset)
    response.headers["X-Total-Count"] = str(total)
    return rows


@router.post("", status_code=201, response_model=schemas.AppointmentOut)
def create(body: schemas.AppointmentIn, db: DB, p=Depends(WRITE)):
    return store.create_appointment(db, p, body)


@router.patch("/{appt_id}", response_model=schemas.AppointmentOut)
def patch(appt_id: str, body: schemas.AppointmentPatch, db: DB, p=Depends(WRITE)):
    return store.patch_appointment(db, p, appt_id, body.model_dump(exclude_unset=True))


@router.post("/{appt_id}/check-in", response_model=schemas.AppointmentOut)
def check_in(appt_id: str, db: DB, p=Depends(WRITE)):
    return store.check_in(db, p, appt_id)
