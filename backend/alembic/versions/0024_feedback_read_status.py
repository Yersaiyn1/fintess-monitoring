"""Track whether members have read trainer feedback notifications."""
from alembic import op
import sqlalchemy as sa

revision = "0024_feedback_read"
down_revision = "0023_trainer_comments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("Trainer_Member_Comments", sa.Column("read_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("Trainer_Member_Comments", "read_at")
