"""Add trainer-authored plans for connected members."""
from alembic import op
import sqlalchemy as sa

revision = "0025_trainer_plans"
down_revision = "0024_feedback_read"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "Trainer_Member_Plans",
        sa.Column("plan_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("trainer_id", sa.Integer(), sa.ForeignKey("Trainers.trainer_id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("Users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), server_default="", nullable=False),
        sa.Column("target_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(16), server_default="active", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'completed')", name="ck_trainer_member_plan_status"),
    )
    op.create_index("ix_Trainer_Member_Plans_trainer_id", "Trainer_Member_Plans", ["trainer_id"])
    op.create_index("ix_Trainer_Member_Plans_user_id", "Trainer_Member_Plans", ["user_id"])
    op.create_index("ix_trainer_member_plans_user_status", "Trainer_Member_Plans", ["user_id", "status", "target_date"])


def downgrade() -> None:
    op.drop_index("ix_trainer_member_plans_user_status", table_name="Trainer_Member_Plans")
    op.drop_index("ix_Trainer_Member_Plans_user_id", table_name="Trainer_Member_Plans")
    op.drop_index("ix_Trainer_Member_Plans_trainer_id", table_name="Trainer_Member_Plans")
    op.drop_table("Trainer_Member_Plans")
