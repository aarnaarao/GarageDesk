"""Knowledge base (Owner only, permission kb.manage): upload, registry, ingestion progress, chunk inspector."""
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, Response, UploadFile

import permissions as perm
import schemas
from database import DB
from deps import require
from errors import AppError
from kb import service
from kb.chunkers import STRATEGIES
from kb.parsers import PARSERS

router = APIRouter(prefix="/api/kb", tags=["knowledge base"])
MANAGE = require(perm.KB_MANAGE)


def _run_opts(strategy: str, chunk_size: int, overlap_pct: int, parser: str) -> dict:
    fields = {}
    if strategy not in STRATEGIES:
        fields["strategy"] = f"Choose one of: {', '.join(STRATEGIES)}."
    if not 50 <= chunk_size <= 2000:
        fields["chunkSize"] = "Use 50 to 2000 tokens."
    if not 0 <= overlap_pct <= 50:
        fields["overlapPct"] = "Use 0 to 50 percent."
    if parser not in PARSERS:
        fields["parser"] = f"Choose one of: {', '.join(PARSERS)}."
    if fields:
        raise AppError(422, "Please fix the highlighted fields.", fields)
    return {"strategy": strategy, "chunkSize": chunk_size, "overlapPct": overlap_pct, "parser": parser}


@router.get("/documents", response_model=list[schemas.DocumentOut])
def list_documents(response: Response, db: DB, p=Depends(MANAGE), q: Optional[str] = None, docType: Optional[str] = None, status: Optional[str] = None,
                   includeDeleted: bool = False, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    rows, total = service.list_documents(db, q, docType, status, includeDeleted, limit, offset)
    response.headers["X-Total-Count"] = str(total)
    return rows


@router.post("/documents", status_code=201, response_model=schemas.DocumentOut)
def upload_document(background: BackgroundTasks, db: DB, p=Depends(MANAGE), file: UploadFile = File(...), docType: str = Form(...), title: str = Form(""),
                    make: str = Form(""), model: str = Form(""), yearFrom: Optional[int] = Form(None), yearTo: Optional[int] = Form(None),
                    allowedRoles: str = Form("Owner,Advisor,Mechanic"), isSynthetic: bool = Form(False), strategy: str = Form("recursive"),
                    chunkSize: int = Form(400), overlapPct: int = Form(15), parser: str = Form("pypdf")):
    opts = _run_opts(strategy, chunkSize, overlapPct, parser)
    meta = {"docType": docType, "title": title, "make": make, "model": model, "yearFrom": yearFrom, "yearTo": yearTo, "allowedRoles": allowedRoles, "isSynthetic": isSynthetic}
    doc = service.create_document(db, p, file.file, file.filename or "upload.pdf", meta, opts)
    db.commit()                                              # the row must be visible before the background task opens its own session
    background.add_task(service.run_pipeline, doc.id, 1, opts)
    return service.get_document(db, str(doc.id))


@router.get("/documents/{doc_id}", response_model=schemas.DocumentOut)
def get_document(doc_id: str, db: DB, p=Depends(MANAGE)):
    return service.get_document(db, doc_id)


@router.delete("/documents/{doc_id}", status_code=204)
def delete_document(doc_id: str, db: DB, p=Depends(MANAGE)):
    service.soft_delete(db, p, doc_id)
    return Response(status_code=204)


@router.post("/documents/{doc_id}/reingest", response_model=schemas.DocumentOut)
def reingest(doc_id: str, body: schemas.ReingestIn, background: BackgroundTasks, db: DB, p=Depends(MANAGE)):
    opts = _run_opts(body.strategy, body.chunkSize, body.overlapPct, body.parser)
    doc = service.request_reingest(db, p, doc_id, opts)
    run = max(j.run for j in doc.jobs)
    db.commit()
    background.add_task(service.run_pipeline, doc.id, run, opts)
    return service.get_document(db, doc_id)


@router.get("/documents/{doc_id}/chunks", response_model=list[schemas.ChunkOut])
def chunks(doc_id: str, response: Response, db: DB, p=Depends(MANAGE), q: Optional[str] = None, page: Optional[int] = Query(None, ge=1),
           limit: int = Query(25, ge=1, le=200), offset: int = Query(0, ge=0)):
    rows, total = service.list_chunks(db, doc_id, q, page, limit, offset)
    response.headers["X-Total-Count"] = str(total)
    return rows
