"""Store personal fitness targets on the member account."""

from alembic import op

revision = "0026_member_goals"
down_revision = "0025_trainer_plans"
branch_labels = None
depends_on = None

TARGETS = (
    ("daily_step_target", "10000"),
    ("weekly_workout_target", "4"),
    ("weekly_minute_target", "150"),
)


def upgrade() -> None:
    for name, default in TARGETS:
        op.execute(
            f'ALTER TABLE "Users" ADD COLUMN IF NOT EXISTS {name} INTEGER NOT NULL DEFAULT {default}'
        )


def downgrade() -> None:
    for name, _ in reversed(TARGETS):
        op.drop_column("Users", name)
