"""Add task categories, weekly plan schedules, and session completion logs."""
from alembic import op
import sqlalchemy as sa

revision = "0028_coaching_routines"
down_revision = "0027_trainer_tasks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("Trainer_Member_Tasks", sa.Column("category", sa.String(length=16), server_default="general", nullable=False))
    op.add_column("Trainer_Member_Plans", sa.Column(
        "schedule_days", sa.JSON(), server_default=sa.text("'[\"mon\",\"wed\",\"fri\"]'"), nullable=False,
    ))
    op.create_table(
        "Trainer_Member_Plan_Completions",
        sa.Column("completion_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("plan_id", sa.Integer(), nullable=False),
        sa.Column("completed_on", sa.Date(), server_default=sa.func.current_date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["plan_id"], ["Trainer_Member_Plans.plan_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("completion_id"),
        sa.UniqueConstraint("plan_id", "completed_on", name="uq_trainer_plan_completion_day"),
    )
    op.create_index(op.f("ix_Trainer_Member_Plan_Completions_plan_id"), "Trainer_Member_Plan_Completions", ["plan_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_Trainer_Member_Plan_Completions_plan_id"), table_name="Trainer_Member_Plan_Completions")
    op.drop_table("Trainer_Member_Plan_Completions")
    op.drop_column("Trainer_Member_Plans", "schedule_days")
    op.drop_column("Trainer_Member_Tasks", "category")
