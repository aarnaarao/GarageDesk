"""Knowledge-base data access: upload and registry, plus the ingestion pipeline that records every stage in ingestion_jobs.
The pipeline NEVER raises: a bad file ends as a failed job with a readable error, and the API keeps running."""
import hashlib
import logging
import os
import re
import shutil
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import BinaryIO, Optional

from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

import config
from database import SessionLocal
from errors import AppError
from models import Chunk, DOC_TYPES, Document, IngestionJob, JOB_STAGES, User
from store import audit

from .chunkers import STRATEGIES, get_chunker
from .cleaner import clean_pages
from .parsers import PARSERS, ParseError, parse_pdf

log = logging.getLogger("uvicorn.error")
ROLES = ("Owner", "Advisor", "Mechanic")
STALE_AFTER = timedelta(minutes=15)       # a run that "has been processing" for longer than this was lost (server restart) and may be started again


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt) -> Optional[str]:
    return dt.astimezone(timezone.utc).isoformat() if dt else None


def storage_dir() -> Path:
    d = Path(config.KB_STORAGE_DIR)
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------- views
def job_view(j: IngestionJob) -> dict:
    return {"id": str(j.id), "run": j.run, "stage": j.stage, "status": j.status, "error": j.error, "details": j.details or {},
            "startedAt": _iso(j.started_at), "finishedAt": _iso(j.finished_at)}


def document_view(d: Document, chunk_count: int) -> dict:
    run = max((j.run for j in d.jobs), default=1)
    jobs = sorted((j for j in d.jobs if j.run == run), key=lambda j: JOB_STAGES.index(j.stage))
    return {"id": str(d.id), "title": d.title, "docType": d.doc_type, "make": d.make, "model": d.model, "yearFrom": d.year_from, "yearTo": d.year_to,
            "allowedRoles": list(d.allowed_roles), "isSynthetic": d.is_synthetic, "filename": d.filename, "sizeBytes": d.size_bytes, "pageCount": d.page_count,
            "status": d.status, "chunkCount": chunk_count, "strategy": d.strategy, "chunkSize": d.chunk_size, "overlapPct": d.overlap_pct,
            "uploadedBy": d.uploader.name, "createdAt": _iso(d.created_at), "deletedAt": _iso(d.deleted_at), "run": run, "jobs": [job_view(j) for j in jobs]}


def _counts(db: Session, ids: list) -> dict:
    if not ids:
        return {}
    return dict(db.execute(select(Chunk.document_id, func.count()).where(Chunk.document_id.in_(ids)).group_by(Chunk.document_id)).all())


def _doc(db: Session, doc_id: str, lock: bool = False) -> Document:
    try:
        key = uuid.UUID(doc_id)
    except ValueError:
        raise AppError(404, "Document not found.")
    stmt = select(Document).where(Document.id == key, Document.deleted_at.is_(None)).options(selectinload(Document.jobs))
    if lock:
        stmt = stmt.with_for_update()
    doc = db.scalar(stmt)
    if doc is None:
        raise AppError(404, "Document not found.")
    return doc


# ---------------------------------------------------------------- registry
def list_documents(db: Session, q: Optional[str], doc_type: Optional[str], status: Optional[str], include_deleted: bool, limit: int, offset: int):
    stmt = select(Document).options(selectinload(Document.jobs), selectinload(Document.uploader))
    if not include_deleted:
        stmt = stmt.where(Document.deleted_at.is_(None))
    if q and q.strip():
        like = "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        stmt = stmt.where(or_(Document.title.ilike(like, escape="\\"), Document.make.ilike(like, escape="\\"), Document.model.ilike(like, escape="\\"), Document.filename.ilike(like, escape="\\")))
    if doc_type:
        stmt = stmt.where(Document.doc_type == doc_type)
    if status:
        stmt = stmt.where(Document.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = db.scalars(stmt.order_by(Document.created_at.desc(), Document.id).limit(limit).offset(offset)).unique().all()
    counts = _counts(db, [d.id for d in rows])
    return [document_view(d, counts.get(d.id, 0)) for d in rows], total


def get_document(db: Session, doc_id: str) -> dict:
    d = _doc(db, doc_id)
    return document_view(d, _counts(db, [d.id]).get(d.id, 0))


def soft_delete(db: Session, actor, doc_id: str) -> None:
    d = _doc(db, doc_id, lock=True)
    if _busy(d):
        raise AppError(409, "This document is still being processed. Try again when it finishes.")
    d.deleted_at = _now()
    audit(db, actor.id, "kb.delete", "document", d.id, f"{d.title} ({d.filename})")


def list_chunks(db: Session, doc_id: str, q: Optional[str], page: Optional[int], limit: int, offset: int):
    d = _doc(db, doc_id)
    stmt = select(Chunk).where(Chunk.document_id == d.id)
    if q and q.strip():
        like = "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        stmt = stmt.where(or_(Chunk.text.ilike(like, escape="\\"), Chunk.section_path.ilike(like, escape="\\")))
    if page:
        stmt = stmt.where(Chunk.page_start <= page, Chunk.page_end >= page)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = db.scalars(stmt.order_by(Chunk.chunk_index).limit(limit).offset(offset)).all()
    return [{"id": str(c.id), "index": c.chunk_index, "text": c.text, "pageStart": c.page_start, "pageEnd": c.page_end, "sectionPath": c.section_path,
             "tokenCount": c.token_count, "strategy": c.strategy, "chunkSize": c.chunk_size, "overlapPct": c.overlap_pct} for c in rows], total


# ---------------------------------------------------------------- upload
def _clean_meta(doc_type: str, title: str, make: str, model: str, year_from, year_to, allowed_roles: str, filename: str) -> dict:
    fields: dict = {}
    if doc_type not in DOC_TYPES:
        fields["docType"] = f"Choose one of: {', '.join(DOC_TYPES)}."
    make, model, title = (make or "").strip(), (model or "").strip(), (title or "").strip()
    if doc_type in ("owner_manual", "service_manual"):
        if not make:
            fields["make"] = "Make is required for a manual."
        if not model:
            fields["model"] = "Model is required for a manual."
    for name, val in (("yearFrom", year_from), ("yearTo", year_to)):
        if val is not None and not 1950 <= val <= 2100:
            fields[name] = "Use a year between 1950 and 2100."
    if year_from is not None and year_to is not None and year_from > year_to and "yearFrom" not in fields:
        fields["yearTo"] = "The last year must not be before the first year."
    roles = [r.strip() for r in (allowed_roles or "").split(",") if r.strip()]
    bad = [r for r in roles if r not in ROLES]
    if bad:
        fields["allowedRoles"] = f"Unknown role: {', '.join(bad)}."
    if len(title) > 200 or len(make) > 60 or len(model) > 60:
        fields["title"] = "Title, make or model is too long."
    if fields:
        raise AppError(422, "Please fix the highlighted fields.", fields)
    roles = sorted(set(roles) | {"Owner"}, key=ROLES.index) if roles else list(ROLES)   # the Owner can always read everything
    return {"title": title or Path(filename).stem[:200], "make": make or None, "model": model or None, "roles": roles}


def _read_pdf_upload(fileobj: BinaryIO, filename: str) -> tuple[str, str, int]:
    """Save the upload to a temp file inside the storage folder while hashing it. Enforces: .pdf name, %PDF- header, size limit."""
    if not filename.lower().endswith(".pdf"):
        raise AppError(422, "Only PDF files can be uploaded.", {"file": "Only PDF files can be uploaded."})
    limit = config.KB_MAX_MB * 1024 * 1024
    sha, size = hashlib.sha256(), 0
    fd, tmp = tempfile.mkstemp(dir=storage_dir(), suffix=".part")
    try:
        with os.fdopen(fd, "wb") as out:
            first = True
            while True:
                block = fileobj.read(1024 * 1024)
                if not block:
                    break
                if first:
                    if not block[:1024].lstrip(b"\x00 \t\r\n").startswith(b"%PDF-"):
                        raise AppError(422, "This does not look like a PDF file.", {"file": "This does not look like a PDF file."})
                    first = False
                size += len(block)
                if size > limit:
                    raise AppError(413, f"The file is larger than the {config.KB_MAX_MB} MB limit.", {"file": f"Maximum size is {config.KB_MAX_MB} MB."})
                sha.update(block)
                out.write(block)
            if size == 0:
                raise AppError(422, "The file is empty.", {"file": "The file is empty."})
        return tmp, sha.hexdigest(), size
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def create_document(db: Session, actor, fileobj: BinaryIO, filename: str, meta_in: dict, run_opts: dict) -> Document:
    filename = re.sub(r"[^\w .()-]", "_", Path(filename or "upload.pdf").name)[:255] or "upload.pdf"
    meta = _clean_meta(meta_in["docType"], meta_in["title"], meta_in["make"], meta_in["model"], meta_in["yearFrom"], meta_in["yearTo"], meta_in["allowedRoles"], filename)
    tmp, sha, size = _read_pdf_upload(fileobj, filename)
    try:
        dup = db.scalar(select(Document).where(Document.sha256 == sha, Document.deleted_at.is_(None)))
        if dup:
            msg = f'This file was already uploaded as "{dup.title}". Delete that document first if you want to upload it again.'
            raise AppError(409, msg, {"file": msg})
        doc_id = uuid.uuid4()
        final = storage_dir() / f"{doc_id}.pdf"
        doc = Document(id=doc_id, title=meta["title"], doc_type=meta_in["docType"], make=meta["make"], model=meta["model"], year_from=meta_in["yearFrom"], year_to=meta_in["yearTo"],
                       allowed_roles=meta["roles"], is_synthetic=bool(meta_in["isSynthetic"]), filename=filename, storage_path=str(final), sha256=sha, size_bytes=size,
                       status="processing", strategy=run_opts["strategy"], chunk_size=run_opts["chunkSize"], overlap_pct=run_opts["overlapPct"], uploaded_by=actor.id)
        db.add(doc)
        db.flush()
        shutil.move(tmp, final)
        tmp = ""
        _new_run(db, doc, 1)
        audit(db, actor.id, "kb.upload", "document", doc.id, f"{doc.title} ({filename}, {size} bytes)")
        db.flush()
        db.refresh(doc, attribute_names=["jobs"])
        doc.uploader = db.get(User, actor.id)
        return doc
    except IntegrityError:                                   # two identical uploads at the same moment: the unique index decides
        db.rollback()
        raise AppError(409, "This file was already uploaded.", {"file": "This file was already uploaded."})
    finally:
        if tmp:
            Path(tmp).unlink(missing_ok=True)


def _busy(doc: Document) -> bool:
    """True while a run is genuinely in progress. A run that has been 'processing' for over 15 minutes was lost (e.g. server restart)."""
    if doc.status != "processing":
        return False
    latest = max((j.started_at or j.created_at for j in doc.jobs), default=doc.created_at)
    return _now() - latest < STALE_AFTER


def _new_run(db: Session, doc: Document, run: int) -> None:
    for stage in JOB_STAGES:
        db.add(IngestionJob(document_id=doc.id, run=run, stage=stage, status="pending"))


def request_reingest(db: Session, actor, doc_id: str, opts: dict) -> Document:
    doc = _doc(db, doc_id, lock=True)
    if _busy(doc):
        raise AppError(409, "This document is already being processed.")
    run = max((j.run for j in doc.jobs), default=0) + 1
    doc.status, doc.strategy, doc.chunk_size, doc.overlap_pct = "processing", opts["strategy"], opts["chunkSize"], opts["overlapPct"]
    _new_run(db, doc, run)
    audit(db, actor.id, "kb.reingest", "document", doc.id, f"{opts['strategy']} {opts['chunkSize']} tokens, {opts['overlapPct']}% overlap, parser {opts['parser']}")
    db.flush()
    db.refresh(doc, attribute_names=["jobs"])
    return doc


# ---------------------------------------------------------------- pipeline
def run_pipeline(doc_id, run: int, opts: dict) -> None:
    """Parse, clean, chunk. Each stage is committed as it starts and ends, so a screen polling the API sees live progress. Never raises."""
    try:
        with SessionLocal() as db:
            _run(db, doc_id, run, opts)
    except Exception:                                       # even the bookkeeping failed: log it, the API must not crash
        log.exception("Ingestion bookkeeping failed for %s", doc_id)


def _run(db: Session, doc_id, run: int, opts: dict) -> None:
    doc = db.get(Document, doc_id)
    jobs = {j.stage: j for j in db.scalars(select(IngestionJob).where(IngestionJob.document_id == doc_id, IngestionJob.run == run)).all()}
    stage = "parse"

    def begin(name):
        nonlocal stage
        stage = name
        jobs[name].status, jobs[name].started_at = "running", _now()
        db.commit()

    def done(name, details):
        jobs[name].status, jobs[name].details, jobs[name].finished_at = "succeeded", details, _now()
        db.commit()

    try:
        begin("parse")
        pages = parse_pdf(doc.storage_path, opts["parser"])
        done("parse", {"parser": opts["parser"], "pages": len(pages), "characters": sum(len(p.text) for p in pages), "pagesWithoutText": [p.number for p in pages if not p.text.strip()]})
        begin("clean")
        cleaned, report = clean_pages(pages)
        done("clean", report.as_dict())
        begin("chunk")
        chunks = get_chunker(opts["strategy"], opts["chunkSize"], opts["overlapPct"]).chunk(cleaned)
        if not chunks:
            raise ParseError("The text was empty after cleaning, so no chunks could be made.")
        db.execute(delete(Chunk).where(Chunk.document_id == doc.id))      # chunks are derived data: a new run replaces the old set
        for i, c in enumerate(chunks):
            db.add(Chunk(document_id=doc.id, ingestion_job_id=jobs["chunk"].id, chunk_index=i, text=c.text, page_start=c.page_start, page_end=c.page_end,
                         section_path=c.section_path, token_count=c.token_count, strategy=opts["strategy"], chunk_size=opts["chunkSize"], overlap_pct=opts["overlapPct"]))
        toks = [c.token_count for c in chunks]
        doc.page_count, doc.status = len(pages), "ready"
        done("chunk", {"strategy": opts["strategy"], "chunkSize": opts["chunkSize"], "overlapPct": opts["overlapPct"], "chunks": len(chunks),
                       "minTokens": min(toks), "maxTokens": max(toks), "avgTokens": round(sum(toks) / len(toks), 1)})
    except Exception as exc:
        db.rollback()
        message = str(exc) if isinstance(exc, (ParseError, ValueError)) else f"Unexpected error while processing ({type(exc).__name__}). See the server log."
        if not isinstance(exc, (ParseError, ValueError)):
            log.exception("Ingestion failed for document %s at stage %s", doc_id, stage)
        jobs = {j.stage: j for j in db.scalars(select(IngestionJob).where(IngestionJob.document_id == doc_id, IngestionJob.run == run)).all()}
        failed = jobs[stage]
        failed.status, failed.error, failed.finished_at = "failed", message[:1000], _now()
        for s in JOB_STAGES[JOB_STAGES.index(stage) + 1:]:
            jobs[s].status = "skipped"
        doc = db.get(Document, doc_id)
        doc.status = "failed"
        db.commit()
