"""Audit log: who did what (logins, user changes, stock adjustments, payments)."""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("audit_log", sa.Column("id", sa.Uuid(), primary_key=True),
                    sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
                    sa.Column("action", sa.String(40), nullable=False), sa.Column("entity", sa.String(30), nullable=False), sa.Column("entity_id", sa.String(64), nullable=True),
                    sa.Column("detail", sa.Text(), server_default=sa.text("''"), nullable=False),
                    sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_audit_time", "audit_log", ["created_at"])
    op.create_index("ix_audit_user", "audit_log", ["user_id"])


def downgrade() -> None:
    op.drop_table("audit_log")
