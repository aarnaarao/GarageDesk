from fastapi import APIRouter, Depends

import schemas
import store
from deps import current_user

router = APIRouter(prefix="/api", tags=["lookups"], dependencies=[Depends(current_user)])


@router.get("/mechanics", response_model=list[schemas.MechanicOut])
def mechanics():
    return store.mechanics()


@router.get("/services", response_model=list[schemas.ServiceOut])
def services():
    return store.services()


@router.get("/parts", response_model=list[schemas.ServiceOut])
def parts():
    return store.parts()


@router.get("/customers", response_model=list[schemas.CustomerFull])
def customers():
    return store.customers()


@router.post("/reset")
def reset():
    store.reset()
    return {"ok": True}
