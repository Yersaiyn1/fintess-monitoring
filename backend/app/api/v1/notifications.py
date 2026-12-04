from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.member_achievement import MemberAchievement
from app.models.trainer import Trainer
from app.models.trainer_access import TrainerAccess
from app.models.user import User
from app.models.trainer_member_comment import TrainerMemberComment
from app.schemas.trainer_connection import InboxNotification
from app.services.achievements import ACHIEVEMENT_TITLES, member_achievements
from app.services.workouts import aware

router = APIRouter()


@router.get("/inbox", response_model=list[InboxNotification])
async def notification_inbox(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    today = await db.scalar(select(func.current_date()))
    reminders = await db.execute(
        select(TrainerAccess, Trainer.full_name)
        .join(Trainer, Trainer.trainer_id == TrainerAccess.trainer_id)
        .where(*due_permissions(user.user_id, today))
        .order_by(TrainerAccess.access_end, TrainerAccess.trainer_id)
    )
    items = [
        InboxNotification(
            notification_id=f"access-{access.trainer_id}-{access.access_end.isoformat()}",
            kind="trainer_access",
            title=name,
            message="",
            created_at=datetime.combine(today, datetime.min.time(), timezone.utc),
            is_read=access.reminder_read_for == access.access_end,
            priority="HIGH" if (access.access_end - today).days <= 2 else "NORMAL",
            days_remaining=(access.access_end - today).days,
        )
        for access, name in reminders.all()
    ]
    feedback = await db.execute(
        select(TrainerMemberComment, Trainer.full_name)
        .join(Trainer, Trainer.trainer_id == TrainerMemberComment.trainer_id)
        .where(TrainerMemberComment.user_id == user.user_id)
        .order_by(TrainerMemberComment.created_at.desc(), TrainerMemberComment.comment_id.desc())
    )
    items.extend(
        InboxNotification(
            notification_id=f"feedback-{comment.comment_id}",
            kind="trainer_feedback",
            title="Trainer feedback",
            message=f"{trainer_name}: {comment.comment_text}",
            created_at=comment.created_at,
            is_read=comment.read_at is not None,
        )
        for comment, trainer_name in feedback.all()
    )
    items.extend(
        InboxNotification(
            notification_id=f"achievement-{achievement.code}",
            kind="achievement",
            title="Achievement unlocked",
            message=ACHIEVEMENT_TITLES[achievement.code],
            created_at=achievement.created_at,
            is_read=achievement.read_at is not None,
        )
        for achievement in await member_achievements(db, user.user_id)
        if achievement.code in ACHIEVEMENT_TITLES
    )
    return sorted(items, key=lambda item: aware(item.created_at), reverse=True)


@router.post("/inbox/read-all", status_code=204)
async def mark_inbox_read(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    today = await db.scalar(select(func.current_date()))
    await db.execute(
        update(TrainerMemberComment)
        .where(TrainerMemberComment.user_id == user.user_id, TrainerMemberComment.read_at.is_(None))
        .values(read_at=now)
    )
    await db.execute(update(TrainerAccess).where(*due_permissions(user.user_id, today))
                     .values(reminder_read_for=TrainerAccess.access_end))
    await db.execute(
        update(MemberAchievement)
        .where(MemberAchievement.user_id == user.user_id, MemberAchievement.read_at.is_(None))
        .values(read_at=now)
    )
    await db.commit()


@router.post("/inbox/{notification_id}/read", status_code=204)
async def mark_inbox_item_read(notification_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if notification_id.startswith("achievement-"):
        code = notification_id.removeprefix("achievement-")
        result = await db.execute(
            update(MemberAchievement)
            .where(MemberAchievement.user_id == user.user_id, MemberAchievement.code == code)
            .values(read_at=func.coalesce(MemberAchievement.read_at, func.now()))
            .returning(MemberAchievement.code)
        )
        if result.scalar_one_or_none() is None:
            raise HTTPException(404, "Notification not found.")
        await db.commit()
        return
    if notification_id.startswith("feedback-"):
        try:
            comment_id = int(notification_id.removeprefix("feedback-"))
        except ValueError:
            raise HTTPException(404, "Notification not found.")
        result = await db.execute(
            update(TrainerMemberComment)
            .where(TrainerMemberComment.comment_id == comment_id, TrainerMemberComment.user_id == user.user_id)
            .values(read_at=datetime.now(timezone.utc))
            .returning(TrainerMemberComment.comment_id)
        )
        if result.scalar_one_or_none() is None:
            raise HTTPException(404, "Notification not found.")
        await db.commit()
        return
    if notification_id.startswith("access-"):
        try:
            _, raw_trainer_id, raw_expiry = notification_id.split("-", 2)
            expiry = date.fromisoformat(raw_expiry)
            trainer_id = int(raw_trainer_id)
        except ValueError:
            raise HTTPException(404, "Notification not found.")
        result = await db.execute(
            update(TrainerAccess).where(*due_permissions(user.user_id, await db.scalar(select(func.current_date()))),
                                       TrainerAccess.trainer_id == trainer_id, TrainerAccess.access_end == expiry)
            .values(reminder_read_for=expiry).returning(TrainerAccess.trainer_id)
        )
        if result.scalar_one_or_none() is None:
            raise HTTPException(404, "Notification not found.")
        await db.commit()
        return
    raise HTTPException(404, "Notification not found.")


class Reminder(BaseModel):
    trainer_id: int
    trainer_name: str
    access_end: date
    days_left: int
    priority: Literal["HIGH", "NORMAL"]
    is_read: bool


def due_permissions(user_id: int, today: date):
    return (
        TrainerAccess.user_id == user_id,
        TrainerAccess.access_start <= today,
        TrainerAccess.access_end > today,
        TrainerAccess.access_end <= today + timedelta(days=7),
    )


@router.get("", response_model=list[Reminder])
async def notifications(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    today = await db.scalar(select(func.current_date()))
    rows = await db.execute(
        select(TrainerAccess, Trainer.full_name)
        .join(Trainer, Trainer.trainer_id == TrainerAccess.trainer_id)
        .where(*due_permissions(user.user_id, today))
        .order_by(TrainerAccess.access_end, TrainerAccess.trainer_id)
    )
    items = []
    for access, name in rows:
        days = (access.access_end - today).days
        items.append(Reminder(trainer_id=access.trainer_id, trainer_name=name,
                              access_end=access.access_end, days_left=days,
                              priority="HIGH" if days <= 2 else "NORMAL",
                              is_read=access.reminder_read_for == access.access_end))
    return items


@router.post("/read-all", status_code=204)
async def read_all(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    today = await db.scalar(select(func.current_date()))
    await db.execute(update(TrainerAccess).where(*due_permissions(user.user_id, today))
                     .values(reminder_read_for=TrainerAccess.access_end))
    await db.commit()


@router.post("/{trainer_id}/{expiry}/read", status_code=204)
async def mark_read(trainer_id: int, expiry: date, user: User = Depends(get_current_user),
                    db: AsyncSession = Depends(get_db)):
    today = await db.scalar(select(func.current_date()))
    result = await db.execute(
        update(TrainerAccess).where(*due_permissions(user.user_id, today),
                                   TrainerAccess.trainer_id == trainer_id, TrainerAccess.access_end == expiry)
        .values(reminder_read_for=expiry).returning(TrainerAccess.trainer_id)
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(404, "Reminder is no longer available.")
    await db.commit()
