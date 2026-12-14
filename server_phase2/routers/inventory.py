from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Response

import permissions as perm
import schemas
import store
from database import DB
from deps import require

router = APIRouter(prefix="/api", tags=["inventory"])
READ = require(perm.INVENTORY_READ)
WRITE = require(perm.INVENTORY_WRITE)


@router.get("/parts", response_model=list[schemas.PartOut])
def list_parts(response: Response, db: DB, p=Depends(READ), q: Optional[str] = None, category: Optional[str] = None, low_stock: Optional[bool] = None,
               active: Optional[bool] = True, sort: Literal["name", "sku", "category", "stockQty", "salePrice"] = "name",
               order: Literal["asc", "desc"] = "asc", limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    rows, total = store.list_parts(db, p, q, category, low_stock, active, sort, order, limit, offset)
    response.headers["X-Total-Count"] = str(total)
    return rows


@router.get("/parts/categories", response_model=list[str], dependencies=[Depends(READ)])
def categories(db: DB):
    return store.categories(db)


@router.post("/parts", status_code=201, response_model=schemas.PartOut)
def create_part(body: schemas.PartCreate, db: DB, p=Depends(WRITE)):
    return store.create_part(db, p, body)


@router.get("/parts/{part_id}", response_model=schemas.PartOut)
def get_part(part_id: str, db: DB, p=Depends(READ)):
    return store.get_part(db, p, part_id)


@router.patch("/parts/{part_id}", response_model=schemas.PartOut)
def patch_part(part_id: str, body: schemas.PartPatch, db: DB, p=Depends(WRITE)):
    return store.patch_part(db, p, part_id, body.model_dump(exclude_unset=True))


@router.get("/parts/{part_id}/movements", response_model=list[schemas.MovementOut], dependencies=[Depends(READ)])
def movements(part_id: str, response: Response, db: DB, type: Optional[Literal["receive", "issue", "return", "adjust"]] = None,
              limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    rows, total = store.movements(db, part_id, type, limit, offset)
    response.headers["X-Total-Count"] = str(total)
    return rows


@router.post("/parts/{part_id}/receive", response_model=schemas.PartOut)
def receive(part_id: str, body: schemas.ReceiveIn, db: DB, p=Depends(WRITE)):
    return store.receive_stock(db, p, part_id, body)


@router.post("/parts/{part_id}/adjust", response_model=schemas.PartOut)
def adjust(part_id: str, body: schemas.AdjustIn, db: DB, p=Depends(WRITE)):
    return store.adjust_stock(db, p, part_id, body)


@router.get("/suppliers", response_model=list[schemas.SupplierOut], dependencies=[Depends(READ)])
def suppliers(db: DB):
    return store.suppliers(db)


@router.post("/suppliers", status_code=201, response_model=schemas.SupplierOut)
def create_supplier(body: schemas.SupplierIn, db: DB, p=Depends(WRITE)):
    return store.create_supplier(db, p, body)


@router.get("/reorder", response_model=list[schemas.ReorderGroup])
def reorder(db: DB, p=Depends(READ)):
    return store.reorder_list(db, p)


@router.get("/reorder.csv")
def reorder_csv(db: DB, p=Depends(READ)):
    return Response(store.reorder_csv(db, p), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="reorder-list.csv"'})
