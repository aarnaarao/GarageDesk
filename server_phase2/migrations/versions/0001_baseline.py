"""Baseline: roles, permissions, users and the Phase 1 tables (customers, vehicles, jobs, lines, events)."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def pk():
    return sa.Column("id", sa.Uuid(), primary_key=True)


def stamp(name="created_at"):
    return sa.Column(name, sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def fk(name, table, nullable=False):
    return sa.Column(name, sa.Uuid(), sa.ForeignKey(f"{table}.id", ondelete="RESTRICT"), nullable=nullable)


def upgrade() -> None:
    op.create_table("roles", pk(), sa.Column("name", sa.String(30), nullable=False, unique=True))
    op.create_table("permissions", pk(), sa.Column("code", sa.String(60), nullable=False, unique=True))
    op.create_table("role_permissions",
                    sa.Column("role_id", sa.Uuid(), sa.ForeignKey("roles.id", ondelete="RESTRICT"), primary_key=True),
                    sa.Column("permission_id", sa.Uuid(), sa.ForeignKey("permissions.id", ondelete="RESTRICT"), primary_key=True))
    op.create_table("users", pk(), sa.Column("email", sa.String(254), nullable=False, unique=True), sa.Column("name", sa.String(80), nullable=False),
                    sa.Column("password_hash", sa.String(100), nullable=False), fk("role_id", "roles"),
                    sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False), stamp(),
                    sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table("customers", pk(), sa.Column("name", sa.String(80), nullable=False), sa.Column("phone", sa.String(15), nullable=False, unique=True), stamp(), stamp("updated_at"))
    op.create_table("vehicles", pk(), fk("customer_id", "customers"), sa.Column("registration", sa.String(20), nullable=False, unique=True),
                    sa.Column("make", sa.String(40), nullable=False), sa.Column("model", sa.String(40), nullable=False), sa.Column("year", sa.Integer(), nullable=False), stamp(), stamp("updated_at"))
    op.create_table("jobs", pk(), sa.Column("number", sa.String(20), nullable=False, unique=True), fk("vehicle_id", "vehicles"),
                    sa.Column("complaint", sa.Text(), nullable=False),
                    sa.Column("status", sa.String(20), server_default=sa.text("'Received'"), nullable=False),
                    sa.Column("priority", sa.String(10), server_default=sa.text("'Normal'"), nullable=False),
                    sa.Column("promised_date", sa.Date(), nullable=False), fk("mechanic_id", "users", True),
                    sa.Column("payment_method", sa.String(10), nullable=True), sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
                    sa.Column("bay", sa.Integer(), nullable=True), sa.Column("parts_waiting", sa.Boolean(), server_default=sa.text("false"), nullable=False),
                    sa.Column("issues", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
                    sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False), fk("created_by", "users"), stamp(), stamp("updated_at"),
                    sa.CheckConstraint("status IN ('Received','In progress','Ready','Delivered')", name="ck_jobs_status"),
                    sa.CheckConstraint("priority IN ('Low','Normal','Urgent')", name="ck_jobs_priority"),
                    sa.CheckConstraint("payment_method IS NULL OR payment_method IN ('Cash','UPI','Card')", name="ck_jobs_payment"),
                    sa.CheckConstraint("bay IS NULL OR bay BETWEEN 1 AND 6", name="ck_jobs_bay"))
    op.create_index("uq_jobs_bay_in_progress", "jobs", ["bay"], unique=True, postgresql_where=sa.text("status = 'In progress' AND bay IS NOT NULL"))
    op.create_index("ix_jobs_status", "jobs", ["status"])
    op.create_index("ix_jobs_mechanic", "jobs", ["mechanic_id"])
    op.create_index("ix_jobs_vehicle", "jobs", ["vehicle_id"])
    op.create_index("ix_jobs_promised", "jobs", ["promised_date"])
    op.create_table("job_lines", pk(), fk("job_id", "jobs"), sa.Column("description", sa.String(200), nullable=False), sa.Column("qty", sa.Integer(), nullable=False),
                    sa.Column("unit_price", sa.Numeric(12, 2), nullable=False), stamp(),
                    sa.CheckConstraint("qty > 0", name="ck_lines_qty"), sa.CheckConstraint("unit_price >= 0", name="ck_lines_price"))
    op.create_index("ix_lines_job", "job_lines", ["job_id"])
    op.create_table("job_events", pk(), fk("job_id", "jobs"), fk("user_id", "users"), sa.Column("action", sa.String(30), nullable=False),
                    sa.Column("detail", sa.Text(), server_default=sa.text("''"), nullable=False), stamp())
    op.create_index("ix_events_job_time", "job_events", ["job_id", "created_at"])
    op.execute("CREATE SEQUENCE job_number_seq START 1001")  # job numbers stay unique even with many requests at once


def downgrade() -> None:
    op.execute("DROP SEQUENCE job_number_seq")
    for t in ("job_events", "job_lines", "jobs", "vehicles", "customers", "users", "role_permissions", "permissions", "roles"):
        op.drop_table(t)
