"""Inventory: suppliers, parts, an append-only stock movement history, and part lines on jobs."""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("suppliers", sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("name", sa.String(120), nullable=False, unique=True),
                    sa.Column("phone", sa.String(30), nullable=True), sa.Column("email", sa.String(254), nullable=True))
    op.create_table("parts", sa.Column("id", sa.Uuid(), primary_key=True), sa.Column("sku", sa.String(40), nullable=False, unique=True),
                    sa.Column("name", sa.String(120), nullable=False), sa.Column("category", sa.String(60), nullable=False), sa.Column("unit", sa.String(20), nullable=False),
                    sa.Column("cost_price", sa.Numeric(12, 2), nullable=False), sa.Column("sale_price", sa.Numeric(12, 2), nullable=False),
                    sa.Column("stock_qty", sa.Integer(), server_default=sa.text("0"), nullable=False), sa.Column("reorder_level", sa.Integer(), server_default=sa.text("0"), nullable=False),
                    sa.Column("supplier_id", sa.Uuid(), sa.ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=True),
                    sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
                    sa.CheckConstraint("stock_qty >= 0", name="ck_parts_stock_nonneg"), sa.CheckConstraint("reorder_level >= 0", name="ck_parts_reorder_nonneg"),
                    sa.CheckConstraint("cost_price >= 0 AND sale_price >= 0", name="ck_parts_prices_nonneg"))
    op.create_index("ix_parts_category", "parts", ["category"])
    op.create_table("stock_movements", sa.Column("id", sa.Uuid(), primary_key=True),
                    sa.Column("part_id", sa.Uuid(), sa.ForeignKey("parts.id", ondelete="RESTRICT"), nullable=False), sa.Column("type", sa.String(10), nullable=False),
                    sa.Column("qty", sa.Integer(), nullable=False), sa.Column("job_id", sa.Uuid(), sa.ForeignKey("jobs.id", ondelete="RESTRICT"), nullable=True),
                    sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("note", sa.Text(), nullable=True),
                    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
                    sa.CheckConstraint("type IN ('receive','issue','return','adjust')", name="ck_movements_type"), sa.CheckConstraint("qty <> 0", name="ck_movements_qty"))
    op.create_index("ix_movements_part_time", "stock_movements", ["part_id", "created_at"])
    op.add_column("job_lines", sa.Column("part_id", sa.Uuid(), sa.ForeignKey("parts.id", ondelete="RESTRICT"), nullable=True))
    op.create_index("ix_lines_part", "job_lines", ["part_id"])


def downgrade() -> None:
    op.drop_index("ix_lines_part", table_name="job_lines")
    op.drop_column("job_lines", "part_id")
    op.drop_table("stock_movements")
    op.drop_table("parts")
    op.drop_table("suppliers")
