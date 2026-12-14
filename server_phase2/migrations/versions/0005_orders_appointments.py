"""purchase orders and appointments

Revision ID: 0005
Revises: 0004
"""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def _fk(table):
    return sa.ForeignKey(f"{table}.id", ondelete="RESTRICT")


def upgrade() -> None:
    op.execute("CREATE SEQUENCE po_number_seq START 1001")
    op.create_table("purchase_orders",
        sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("number", sa.String(20), nullable=False, unique=True),
        sa.Column("supplier_id", sa.Uuid(), _fk("suppliers"), nullable=False), sa.Column("status", sa.String(12), server_default=sa.text("'Draft'"), nullable=False),
        sa.Column("note", sa.Text()), sa.Column("created_by", sa.Uuid(), _fk("users"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("ordered_at", sa.DateTime(timezone=True)), sa.Column("received_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('Draft','Ordered','Received','Cancelled')", name="ck_po_status"))
    op.create_index("ix_po_status", "purchase_orders", ["status"])
    op.create_table("purchase_order_lines",
        sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("po_id", sa.Uuid(), _fk("purchase_orders"), nullable=False),
        sa.Column("part_id", sa.Uuid(), _fk("parts"), nullable=False), sa.Column("qty_ordered", sa.Integer(), nullable=False),
        sa.Column("qty_received", sa.Integer(), server_default=sa.text("0"), nullable=False), sa.Column("unit_cost", sa.Numeric(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("qty_ordered > 0", name="ck_pol_ordered"), sa.CheckConstraint("qty_received >= 0 AND qty_received <= qty_ordered", name="ck_pol_received"),
        sa.UniqueConstraint("po_id", "part_id", name="uq_pol_part"))
    op.create_table("appointments",
        sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("customer_name", sa.String(80), nullable=False), sa.Column("phone", sa.String(15), nullable=False),
        sa.Column("registration", sa.String(20), nullable=False), sa.Column("make", sa.String(40), nullable=False), sa.Column("model", sa.String(40), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False), sa.Column("complaint", sa.Text(), nullable=False), sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(12), server_default=sa.text("'Booked'"), nullable=False), sa.Column("job_id", sa.Uuid(), _fk("jobs")),
        sa.Column("created_by", sa.Uuid(), _fk("users"), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('Booked','Arrived','Cancelled','No-show')", name="ck_appt_status"))
    op.create_index("ix_appt_time", "appointments", ["scheduled_at"])


def downgrade() -> None:
    op.drop_table("appointments")
    op.drop_table("purchase_order_lines")
    op.drop_table("purchase_orders")
    op.execute("DROP SEQUENCE po_number_seq")
