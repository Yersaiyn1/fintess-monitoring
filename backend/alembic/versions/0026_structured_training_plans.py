"""Add weekly frequency and exercise details to trainer plans."""
from alembic import op
import sqlalchemy as sa

revision = "0026_structured_plans"
down_revision = "0025_trainer_plans"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("Trainer_Member_Plans", sa.Column("frequency_per_week", sa.SmallInteger(), server_default="3", nullable=False))
    op.add_column("Trainer_Member_Plans", sa.Column("exercises", sa.JSON(), server_default=sa.text("'[]'"), nullable=False))


def downgrade() -> None:
    op.drop_column("Trainer_Member_Plans", "exercises")
    op.drop_column("Trainer_Member_Plans", "frequency_per_week")
