from fastapi import APIRouter, Depends, Query

import schemas
import store
from deps import current_user, require

router = APIRouter(prefix="/api", tags=["dashboard and reports"], dependencies=[Depends(current_user)])
MANAGERS = [Depends(require("Advisor", "Owner"))]   # money figures are not for mechanics


@router.get("/dashboard", response_model=schemas.DashboardOut, dependencies=MANAGERS)
def dashboard():
    return store.dashboard()


@router.get("/activity", response_model=list[schemas.EventOut])
def activity(limit: int = Query(10, ge=1, le=50)):
    return store.activity(limit)


@router.get("/reports/revenue", response_model=list[schemas.RevenueDay], dependencies=MANAGERS)
def revenue(days: int = Query(7, ge=1, le=30)):
    return store.revenue(days)
