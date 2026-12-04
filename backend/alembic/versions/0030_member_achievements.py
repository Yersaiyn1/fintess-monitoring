"""Store each member achievement and its notification read status."""

import sqlalchemy as sa
from alembic import op

revision = "0030_member_achievements"
down_revision = "0029_goals_and_coaching"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "Member_Achievements",
        sa.Column("user_id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(32), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(["user_id"], ["Users.user_id"], ondelete="CASCADE"),
    )


def downgrade() -> None:
    op.drop_table("Member_Achievements")
