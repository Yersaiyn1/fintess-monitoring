from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.member_achievement import MemberAchievement
from app.services.dashboard import build_week


ACHIEVEMENT_TITLES = {
    "step_day": "10,000-step day",
    "calorie_day": "500 kcal in a day",
    "active_week": "150 active minutes",
}


async def member_achievements(db: AsyncSession, user_id: int) -> list[MemberAchievement]:
    query = select(MemberAchievement).where(MemberAchievement.user_id == user_id)
    achievements = list((await db.scalars(query)).all())
    pending = ACHIEVEMENT_TITLES.keys() - {achievement.code for achievement in achievements}
    if not pending:
        return achievements

    week = await build_week(db, user_id)
    earned = {
        "step_day": any(day.steps >= 10_000 for day in week),
        "calorie_day": any(day.calories >= 500 for day in week),
        "active_week": sum(day.activeMinutes for day in week) >= 150,
    }
    rows = [{"user_id": user_id, "code": code} for code in sorted(pending) if earned[code]]
    if rows:
        insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert
        await db.execute(
            insert(MemberAchievement).values(rows).on_conflict_do_nothing(
                index_elements=["user_id", "code"]
            )
        )
        await db.commit()
        achievements = list((await db.scalars(query)).all())
    return achievements
