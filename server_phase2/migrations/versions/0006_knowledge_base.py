"""knowledge base: pgvector, documents, ingestion_jobs, chunks, kb.manage permission

Revision ID: 0006
Revises: 0005

The embedding column is vector(1024) and stays empty until week 2. If the embedding model you choose has another size
(384, 768, 1536...), change it in a new migration before you fill it: ALTER TABLE chunks ALTER COLUMN embedding TYPE vector(N).
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def _fk(table):
    return sa.ForeignKey(f"{table}.id", ondelete="RESTRICT")


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")      # needs the pgvector image/package: see README (docker image pgvector/pgvector:pg16)
    op.create_table("documents",
        sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("title", sa.String(200), nullable=False),
        sa.Column("doc_type", sa.String(20), nullable=False), sa.Column("make", sa.String(60)), sa.Column("model", sa.String(60)),
        sa.Column("year_from", sa.Integer()), sa.Column("year_to", sa.Integer()),
        sa.Column("allowed_roles", postgresql.ARRAY(sa.String(30)), server_default=sa.text("'{Owner,Advisor,Mechanic}'"), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False), sa.Column("storage_path", sa.String(500), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False), sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("page_count", sa.Integer()), sa.Column("status", sa.String(12), server_default=sa.text("'uploaded'"), nullable=False),
        sa.Column("strategy", sa.String(12)), sa.Column("chunk_size", sa.Integer()), sa.Column("overlap_pct", sa.Integer()),
        sa.Column("uploaded_by", sa.Uuid(), _fk("users"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("doc_type IN ('owner_manual','service_manual','policy','warranty','other')", name="ck_documents_type"),
        sa.CheckConstraint("status IN ('uploaded','processing','ready','failed')", name="ck_documents_status"),
        sa.CheckConstraint("year_from IS NULL OR year_to IS NULL OR year_from <= year_to", name="ck_documents_years"))
    op.create_index("uq_documents_sha256_live", "documents", ["sha256"], unique=True, postgresql_where=sa.text("deleted_at IS NULL"))
    op.create_index("ix_documents_created", "documents", ["created_at"])
    op.create_table("ingestion_jobs",
        sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("document_id", sa.Uuid(), _fk("documents"), nullable=False),
        sa.Column("run", sa.Integer(), server_default=sa.text("1"), nullable=False), sa.Column("stage", sa.String(8), nullable=False),
        sa.Column("status", sa.String(10), server_default=sa.text("'pending'"), nullable=False), sa.Column("error", sa.Text()),
        sa.Column("details", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.clock_timestamp(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)), sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("stage IN ('parse','clean','chunk')", name="ck_jobs_stage"),
        sa.CheckConstraint("status IN ('pending','running','succeeded','failed','skipped')", name="ck_jobs_status"),
        sa.UniqueConstraint("document_id", "run", "stage", name="uq_jobs_doc_run_stage"))
    op.create_index("ix_jobs_document", "ingestion_jobs", ["document_id"])
    op.create_table("chunks",
        sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("document_id", sa.Uuid(), _fk("documents"), nullable=False),
        sa.Column("ingestion_job_id", sa.Uuid(), _fk("ingestion_jobs")), sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False), sa.Column("page_start", sa.Integer(), nullable=False), sa.Column("page_end", sa.Integer(), nullable=False),
        sa.Column("section_path", sa.Text(), server_default=sa.text("''"), nullable=False), sa.Column("token_count", sa.Integer(), nullable=False),
        sa.Column("strategy", sa.String(12), nullable=False), sa.Column("chunk_size", sa.Integer(), nullable=False), sa.Column("overlap_pct", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("page_start >= 1 AND page_end >= page_start", name="ck_chunks_pages"),
        sa.UniqueConstraint("document_id", "chunk_index", name="uq_chunks_doc_index"))
    op.execute("ALTER TABLE chunks ADD COLUMN embedding vector(1024)")
    op.create_index("ix_chunks_document", "chunks", ["document_id"])
    # the new permission, for databases that already have roles (a fresh database gets it from seed.py)
    op.execute("INSERT INTO permissions (id, code) SELECT gen_random_uuid(), 'kb.manage' WHERE NOT EXISTS (SELECT 1 FROM permissions WHERE code = 'kb.manage')")
    op.execute("""INSERT INTO role_permissions (role_id, permission_id)
                  SELECT r.id, p.id FROM roles r, permissions p WHERE r.name = 'Owner' AND p.code = 'kb.manage'
                  AND NOT EXISTS (SELECT 1 FROM role_permissions rp WHERE rp.role_id = r.id AND rp.permission_id = p.id)""")


def downgrade() -> None:
    op.execute("DELETE FROM role_permissions WHERE permission_id IN (SELECT id FROM permissions WHERE code = 'kb.manage')")
    op.execute("DELETE FROM permissions WHERE code = 'kb.manage'")
    op.drop_table("chunks")
    op.drop_table("ingestion_jobs")
    op.drop_table("documents")
    # the vector extension is left installed on purpose: dropping it could break other databases' objects and costs nothing to keep
