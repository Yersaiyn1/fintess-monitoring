"""Add consent-based trainer and member connection requests.

Revision ID: 0022_connections
Revises: 0021_trainers
"""
from alembic import op
import sqlalchemy as sa

revision = "0022_connections"
down_revision = "0021_trainers"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "Trainer_Connection_Requests",
        sa.Column("request_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("Users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("trainer_id", sa.Integer(), sa.ForeignKey("Trainers.trainer_id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(20), server_default="pending", nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('pending', 'accepted', 'declined', 'cancelled')", name="ck_trainer_connection_request_status"),
    )
    op.create_index(
        "uq_trainer_connection_pending_user",
        "Trainer_Connection_Requests",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.create_index(
        "ix_trainer_connection_requests_trainer_status",
        "Trainer_Connection_Requests",
        ["trainer_id", "status", "requested_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_trainer_connection_requests_trainer_status", table_name="Trainer_Connection_Requests")
    op.drop_index("uq_trainer_connection_pending_user", table_name="Trainer_Connection_Requests")
    op.drop_table("Trainer_Connection_Requests")
