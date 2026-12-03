"""Add trainer-assigned member tasks."""
from alembic import op
import sqlalchemy as sa

revision = "0027_trainer_tasks"
down_revision = "0026_structured_plans"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "Trainer_Member_Tasks",
        sa.Column("task_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("trainer_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), server_default="", nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("priority", sa.String(length=12), server_default="normal", nullable=False),
        sa.Column("status", sa.String(length=16), server_default="active", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'completed')", name="ck_trainer_member_task_status"),
        sa.ForeignKeyConstraint(["trainer_id"], ["Trainers.trainer_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["Users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("task_id"),
    )
    op.create_index(op.f("ix_Trainer_Member_Tasks_trainer_id"), "Trainer_Member_Tasks", ["trainer_id"], unique=False)
    op.create_index(op.f("ix_Trainer_Member_Tasks_user_id"), "Trainer_Member_Tasks", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_Trainer_Member_Tasks_user_id"), table_name="Trainer_Member_Tasks")
    op.drop_index(op.f("ix_Trainer_Member_Tasks_trainer_id"), table_name="Trainer_Member_Tasks")
    op.drop_table("Trainer_Member_Tasks")
