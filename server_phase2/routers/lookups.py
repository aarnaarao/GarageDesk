from fastapi import APIRouter, Depends, Query

import permissions as perm
import schemas
import store
from database import DB
from deps import require

router = APIRouter(prefix="/api", tags=["lookups and reports"])
ANY_JOB = require(perm.JOBS_READ_ALL, perm.JOBS_READ_OWN)


@router.get("/services", response_model=list[schemas.ServiceOut], dependencies=[Depends(ANY_JOB)])
def services(db: DB):
    return store.services(db)


@router.get("/customers", response_model=list[schemas.CustomerFull], dependencies=[Depends(require(perm.JOBS_READ_ALL))])
def customers(db: DB):
    return store.customers(db)


@router.get("/dashboard", response_model=schemas.DashboardOut, dependencies=[Depends(require(perm.DASHBOARD_VIEW))])
def dashboard(db: DB):
    return store.dashboard(db)


@router.get("/activity", response_model=list[schemas.EventOut], dependencies=[Depends(require(perm.JOBS_READ_ALL))])
def activity(db: DB, limit: int = Query(10, ge=1, le=50)):
    return store.activity(db, limit)


@router.get("/reports/revenue", response_model=list[schemas.RevenueDay], dependencies=[Depends(require(perm.DASHBOARD_VIEW))])
def revenue(db: DB, days: int = Query(7, ge=1, le=30)):
    return store.revenue(db, days)


@router.get("/reports/overview", response_model=schemas.ReportOut, dependencies=[Depends(require(perm.DASHBOARD_VIEW))])
def overview(db: DB, days: int = Query(30, ge=1, le=365)):
    return store.reports_overview(db, days)
