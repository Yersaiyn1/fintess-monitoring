"""Add trainer feedback notes visible to connected members."""
from alembic import op
import sqlalchemy as sa

revision = "0023_trainer_comments"
down_revision = "0022_connections"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "Trainer_Member_Comments",
        sa.Column("comment_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("trainer_id", sa.Integer(), sa.ForeignKey("Trainers.trainer_id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("Users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("comment_text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_Trainer_Member_Comments_trainer_id", "Trainer_Member_Comments", ["trainer_id"])
    op.create_index("ix_Trainer_Member_Comments_user_id", "Trainer_Member_Comments", ["user_id"])
    op.create_index("ix_trainer_member_comments_created", "Trainer_Member_Comments", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_trainer_member_comments_created", table_name="Trainer_Member_Comments")
    op.drop_index("ix_Trainer_Member_Comments_user_id", table_name="Trainer_Member_Comments")
    op.drop_index("ix_Trainer_Member_Comments_trainer_id", table_name="Trainer_Member_Comments")
    op.drop_table("Trainer_Member_Comments")
