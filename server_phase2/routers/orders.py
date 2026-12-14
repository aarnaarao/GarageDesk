from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Response

import permissions as perm
import schemas
import store
from database import DB
from deps import require

router = APIRouter(prefix="/api/purchase-orders", tags=["purchase orders"])
READ = Depends(require(perm.INVENTORY_READ))
WRITE = require(perm.INVENTORY_WRITE)


@router.get("", response_model=list[schemas.PoOut], dependencies=[READ])
def list_orders(response: Response, db: DB, status: Optional[Literal["Draft", "Ordered", "Received", "Cancelled"]] = None,
                limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    rows, total = store.list_pos(db, status, limit, offset)
    response.headers["X-Total-Count"] = str(total)
    return rows


@router.post("", status_code=201, response_model=schemas.PoOut)
def create_order(body: schemas.PoCreate, db: DB, p=Depends(WRITE)):
    return store.create_po(db, p, body)


@router.get("/{po_id}", response_model=schemas.PoOut, dependencies=[READ])
def get_order(po_id: str, db: DB):
    return store.get_po(db, po_id)


@router.post("/{po_id}/order", response_model=schemas.PoOut)
def order(po_id: str, db: DB, p=Depends(WRITE)):
    return store.order_po(db, p, po_id)


@router.post("/{po_id}/receive", response_model=schemas.PoOut)
def receive(po_id: str, body: schemas.PoReceiveIn, db: DB, p=Depends(WRITE)):
    return store.receive_po(db, p, po_id, body)


@router.post("/{po_id}/cancel", response_model=schemas.PoOut)
def cancel(po_id: str, db: DB, p=Depends(WRITE)):
    return store.cancel_po(db, p, po_id)
