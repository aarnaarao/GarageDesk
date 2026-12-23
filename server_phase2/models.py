"""ORM models. Ids are UUIDs, money is NUMERIC(12,2), timestamps are timestamptz (UTC), foreign keys are ON DELETE RESTRICT."""
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint, Uuid, func, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base

STATUSES = ("Received", "In progress", "Ready", "Delivered")
PRIORITIES = ("Low", "Normal", "Urgent")
MOVEMENT_TYPES = ("receive", "issue", "return", "adjust")


def pk() -> Mapped[uuid.UUID]:
    return mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


def stamp(**kw):
    return mapped_column(DateTime(timezone=True), server_default=func.now(), **kw)


def fk(table: str, nullable: bool = False):
    return mapped_column(Uuid, ForeignKey(f"{table}.id", ondelete="RESTRICT"), nullable=nullable)


class Role(Base):
    __tablename__ = "roles"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(30), unique=True)


class Permission(Base):
    __tablename__ = "permissions"
    id: Mapped[uuid.UUID] = pk()
    code: Mapped[str] = mapped_column(String(60), unique=True)


class RolePermission(Base):
    __tablename__ = "role_permissions"
    role_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("roles.id", ondelete="RESTRICT"), primary_key=True)
    permission_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("permissions.id", ondelete="RESTRICT"), primary_key=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = pk()
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(100))
    role_id: Mapped[uuid.UUID] = fk("roles")
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created_at: Mapped[datetime] = stamp()
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    must_change_password: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    role: Mapped[Role] = relationship()


class Supplier(Base):
    __tablename__ = "suppliers"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(120), unique=True)
    phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(254), nullable=True)


class Part(Base):
    __tablename__ = "parts"
    id: Mapped[uuid.UUID] = pk()
    sku: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(60))
    unit: Mapped[str] = mapped_column(String(20))
    cost_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    sale_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    stock_qty: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    reorder_level: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    supplier_id: Mapped[Optional[uuid.UUID]] = fk("suppliers", nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    supplier: Mapped[Optional[Supplier]] = relationship()
    __table_args__ = (
        CheckConstraint("stock_qty >= 0", name="ck_parts_stock_nonneg"),
        CheckConstraint("reorder_level >= 0", name="ck_parts_reorder_nonneg"),
        CheckConstraint("cost_price >= 0 AND sale_price >= 0", name="ck_parts_prices_nonneg"),
        Index("ix_parts_category", "category"),
    )


class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str] = mapped_column(String(15), unique=True)
    created_at: Mapped[datetime] = stamp()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    vehicles: Mapped[list["Vehicle"]] = relationship(back_populates="customer")


class Vehicle(Base):
    __tablename__ = "vehicles"
    id: Mapped[uuid.UUID] = pk()
    customer_id: Mapped[uuid.UUID] = fk("customers")
    registration: Mapped[str] = mapped_column(String(20), unique=True)
    make: Mapped[str] = mapped_column(String(40))
    model: Mapped[str] = mapped_column(String(40))
    year: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = stamp()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    customer: Mapped[Customer] = relationship(back_populates="vehicles")
    jobs: Mapped[list["Job"]] = relationship(back_populates="vehicle")


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[uuid.UUID] = pk()
    number: Mapped[str] = mapped_column(String(20), unique=True)
    vehicle_id: Mapped[uuid.UUID] = fk("vehicles")
    complaint: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'Received'"))
    priority: Mapped[str] = mapped_column(String(10), server_default=text("'Normal'"))
    promised_date: Mapped[date] = mapped_column(Date)
    mechanic_id: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    payment_method: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    bay: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    parts_waiting: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    issues: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    version: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    created_by: Mapped[uuid.UUID] = fk("users")
    created_at: Mapped[datetime] = stamp()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    vehicle: Mapped[Vehicle] = relationship(back_populates="jobs")
    mechanic: Mapped[Optional[User]] = relationship(foreign_keys=[mechanic_id])
    lines: Mapped[list["JobLine"]] = relationship(back_populates="job", order_by="JobLine.created_at")
    __table_args__ = (
        CheckConstraint("status IN ('Received','In progress','Ready','Delivered')", name="ck_jobs_status"),
        CheckConstraint("priority IN ('Low','Normal','Urgent')", name="ck_jobs_priority"),
        CheckConstraint("payment_method IS NULL OR payment_method IN ('Cash','UPI','Card')", name="ck_jobs_payment"),
        CheckConstraint("bay IS NULL OR bay BETWEEN 1 AND 6", name="ck_jobs_bay"),
        # The database itself refuses to put two cars in one bay.
        Index("uq_jobs_bay_in_progress", "bay", unique=True, postgresql_where=text("status = 'In progress' AND bay IS NOT NULL")),
        Index("ix_jobs_status", "status"), Index("ix_jobs_mechanic", "mechanic_id"), Index("ix_jobs_vehicle", "vehicle_id"), Index("ix_jobs_promised", "promised_date"),
    )


class JobLine(Base):
    __tablename__ = "job_lines"
    id: Mapped[uuid.UUID] = pk()
    job_id: Mapped[uuid.UUID] = fk("jobs")
    part_id: Mapped[Optional[uuid.UUID]] = fk("parts", nullable=True)
    description: Mapped[str] = mapped_column(String(200))
    qty: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))  # a snapshot: later price changes never rewrite old invoices
    created_at: Mapped[datetime] = stamp()
    job: Mapped[Job] = relationship(back_populates="lines")
    __table_args__ = (CheckConstraint("qty > 0", name="ck_lines_qty"), CheckConstraint("unit_price >= 0", name="ck_lines_price"), Index("ix_lines_job", "job_id"), Index("ix_lines_part", "part_id"))


class StockMovement(Base):
    """Append-only: rows are never edited or deleted. parts.stock_qty is the running total of these."""
    __tablename__ = "stock_movements"
    id: Mapped[uuid.UUID] = pk()
    part_id: Mapped[uuid.UUID] = fk("parts")
    type: Mapped[str] = mapped_column(String(10))
    qty: Mapped[int] = mapped_column(Integer)  # signed: issues are negative
    job_id: Mapped[Optional[uuid.UUID]] = fk("jobs", nullable=True)
    user_id: Mapped[uuid.UUID] = fk("users")
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = stamp()
    part: Mapped[Part] = relationship()
    user: Mapped[User] = relationship()
    job: Mapped[Optional[Job]] = relationship()
    __table_args__ = (
        CheckConstraint("type IN ('receive','issue','return','adjust')", name="ck_movements_type"),
        CheckConstraint("qty <> 0", name="ck_movements_qty"),
        Index("ix_movements_part_time", "part_id", "created_at"),
    )


class JobEvent(Base):
    """Per-job activity (the Phase 1 history and activity feed)."""
    __tablename__ = "job_events"
    id: Mapped[uuid.UUID] = pk()
    job_id: Mapped[uuid.UUID] = fk("jobs")
    user_id: Mapped[uuid.UUID] = fk("users")
    action: Mapped[str] = mapped_column(String(30))
    detail: Mapped[str] = mapped_column(Text, server_default=text("''"))
    created_at: Mapped[datetime] = stamp()
    job: Mapped[Job] = relationship()
    user: Mapped[User] = relationship()
    __table_args__ = (Index("ix_events_job_time", "job_id", "created_at"),)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[Optional[uuid.UUID]] = fk("users", nullable=True)
    action: Mapped[str] = mapped_column(String(40))
    entity: Mapped[str] = mapped_column(String(30))
    entity_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    detail: Mapped[str] = mapped_column(Text, server_default=text("''"))
    created_at: Mapped[datetime] = stamp()
    user: Mapped[Optional[User]] = relationship()
    __table_args__ = (Index("ix_audit_time", "created_at"), Index("ix_audit_user", "user_id"))


class IdempotencyKey(Base):
    """A repeated request with the same Idempotency-Key returns the first result instead of doing the work twice."""
    __tablename__ = "idempotency_keys"
    key: Mapped[str] = mapped_column(String(160), primary_key=True)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = stamp()


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    id: Mapped[uuid.UUID] = pk()
    number: Mapped[str] = mapped_column(String(20), unique=True)
    supplier_id: Mapped[uuid.UUID] = fk("suppliers")
    status: Mapped[str] = mapped_column(String(12), server_default=text("'Draft'"))
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = fk("users")
    created_at: Mapped[datetime] = stamp()
    ordered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    received_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    supplier: Mapped[Supplier] = relationship()
    creator: Mapped[User] = relationship()
    lines: Mapped[list["PurchaseOrderLine"]] = relationship(back_populates="po", order_by="PurchaseOrderLine.created_at")
    __table_args__ = (CheckConstraint("status IN ('Draft','Ordered','Received','Cancelled')", name="ck_po_status"), Index("ix_po_status", "status"))


class PurchaseOrderLine(Base):
    __tablename__ = "purchase_order_lines"
    id: Mapped[uuid.UUID] = pk()
    po_id: Mapped[uuid.UUID] = fk("purchase_orders")
    part_id: Mapped[uuid.UUID] = fk("parts")
    qty_ordered: Mapped[int] = mapped_column(Integer)
    qty_received: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    created_at: Mapped[datetime] = stamp()
    po: Mapped[PurchaseOrder] = relationship(back_populates="lines")
    part: Mapped[Part] = relationship()
    __table_args__ = (CheckConstraint("qty_ordered > 0", name="ck_pol_ordered"), CheckConstraint("qty_received >= 0 AND qty_received <= qty_ordered", name="ck_pol_received"),
                      UniqueConstraint("po_id", "part_id", name="uq_pol_part"))


class Appointment(Base):
    __tablename__ = "appointments"
    id: Mapped[uuid.UUID] = pk()
    customer_name: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str] = mapped_column(String(15))
    registration: Mapped[str] = mapped_column(String(20))
    make: Mapped[str] = mapped_column(String(40))
    model: Mapped[str] = mapped_column(String(40))
    year: Mapped[int] = mapped_column(Integer)
    complaint: Mapped[str] = mapped_column(Text)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(12), server_default=text("'Booked'"))
    job_id: Mapped[Optional[uuid.UUID]] = fk("jobs", nullable=True)
    created_by: Mapped[uuid.UUID] = fk("users")
    created_at: Mapped[datetime] = stamp()
    job: Mapped[Optional[Job]] = relationship()
    __table_args__ = (CheckConstraint("status IN ('Booked','Arrived','Cancelled','No-show')", name="ck_appt_status"), Index("ix_appt_time", "scheduled_at"))


DOC_TYPES = ("owner_manual", "service_manual", "policy", "warranty", "other")
DOC_STATUSES = ("uploaded", "processing", "ready", "failed")
JOB_STAGES = ("parse", "clean", "chunk")
JOB_STATUSES = ("pending", "running", "succeeded", "failed", "skipped")


class Document(Base):
    """One uploaded PDF. Soft-deleted (deleted_at) rather than removed. The same file (sha256) cannot be live twice."""
    __tablename__ = "documents"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(200))
    doc_type: Mapped[str] = mapped_column(String(20))
    make: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    model: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    year_from: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    year_to: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    allowed_roles: Mapped[list[str]] = mapped_column(ARRAY(String(30)), server_default=text("'{Owner,Advisor,Mechanic}'"))
    is_synthetic: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    filename: Mapped[str] = mapped_column(String(255))
    storage_path: Mapped[str] = mapped_column(String(500))
    sha256: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer)
    page_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(12), server_default=text("'uploaded'"))
    strategy: Mapped[Optional[str]] = mapped_column(String(12), nullable=True)
    chunk_size: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    overlap_pct: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    uploaded_by: Mapped[uuid.UUID] = fk("users")
    created_at: Mapped[datetime] = stamp()
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    jobs: Mapped[list["IngestionJob"]] = relationship(back_populates="document", order_by="IngestionJob.created_at")
    uploader: Mapped[User] = relationship()
    __table_args__ = (
        CheckConstraint("doc_type IN ('owner_manual','service_manual','policy','warranty','other')", name="ck_documents_type"),
        CheckConstraint("status IN ('uploaded','processing','ready','failed')", name="ck_documents_status"),
        CheckConstraint("year_from IS NULL OR year_to IS NULL OR year_from <= year_to", name="ck_documents_years"),
        Index("uq_documents_sha256_live", "sha256", unique=True, postgresql_where=text("deleted_at IS NULL")),
        Index("ix_documents_created", "created_at"),
    )


class IngestionJob(Base):
    """One stage (parse, clean or chunk) of one ingestion run of a document, with its status, error and numbers."""
    __tablename__ = "ingestion_jobs"
    id: Mapped[uuid.UUID] = pk()
    document_id: Mapped[uuid.UUID] = fk("documents")
    run: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    stage: Mapped[str] = mapped_column(String(8))
    status: Mapped[str] = mapped_column(String(10), server_default=text("'pending'"))
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    details: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp())
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    document: Mapped[Document] = relationship(back_populates="jobs")
    __table_args__ = (
        CheckConstraint("stage IN ('parse','clean','chunk')", name="ck_jobs_stage"),
        CheckConstraint("status IN ('pending','running','succeeded','failed','skipped')", name="ck_jobs_status"),
        UniqueConstraint("document_id", "run", "stage", name="uq_jobs_doc_run_stage"),
        Index("ix_jobs_document", "document_id"),
    )


EMPTY_TEXT = text("''")      # module-level: inside Chunk a column called "text" hides the sqlalchemy text() function


class Chunk(Base):
    """A passage of a document: its text, page range, section path and token count. The embedding column (pgvector) exists in the
    database (migration 0006) but is not mapped here yet: it stays empty until week 2."""
    __tablename__ = "chunks"
    id: Mapped[uuid.UUID] = pk()
    document_id: Mapped[uuid.UUID] = fk("documents")
    ingestion_job_id: Mapped[Optional[uuid.UUID]] = fk("ingestion_jobs", nullable=True)
    chunk_index: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    page_start: Mapped[int] = mapped_column(Integer)
    page_end: Mapped[int] = mapped_column(Integer)
    section_path: Mapped[str] = mapped_column(Text, server_default=EMPTY_TEXT)
    token_count: Mapped[int] = mapped_column(Integer)
    strategy: Mapped[str] = mapped_column(String(12))
    chunk_size: Mapped[int] = mapped_column(Integer)
    overlap_pct: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = stamp()
    document: Mapped[Document] = relationship()
    __table_args__ = (
        CheckConstraint("page_start >= 1 AND page_end >= page_start", name="ck_chunks_pages"),
        UniqueConstraint("document_id", "chunk_index", name="uq_chunks_doc_index"),
        Index("ix_chunks_document", "document_id"),
    )
