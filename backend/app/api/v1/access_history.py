from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.access_log import AccessLog
from app.models.trainer import Trainer
from app.models.user import User

router = APIRouter()


class HistoryEntry(BaseModel):
    log_id: int
    trainer_name: str
    accessed_at: datetime
    action: str
    result: str


class HistoryPage(BaseModel):
    items: list[HistoryEntry]
    has_more: bool


@router.get('', response_model=HistoryPage)
async def access_history(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    trainer: str = Query('', max_length=100),
    from_date: date | None = None,
    to_date: date | None = None,
    result: Literal['GRANTED', 'DENIED'] | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    if from_date and to_date and from_date > to_date:
        raise HTTPException(422, 'Invalid date range.')
    if to_date == date.max:
        raise HTTPException(422, 'Invalid end date.')
    # Never accept a member ID from the browser.
    query = (select(AccessLog, Trainer.full_name)
             .join(Trainer, Trainer.trainer_id == AccessLog.trainer_id)
             .where(AccessLog.user_id == user.user_id))
    if trainer.strip():
        query = query.where(Trainer.full_name.icontains(trainer.strip(), autoescape=True))
    if from_date:
        query = query.where(AccessLog.accessed_at >= datetime.combine(from_date, time.min, timezone.utc))
    if to_date:
        query = query.where(AccessLog.accessed_at < datetime.combine(to_date + timedelta(days=1), time.min, timezone.utc))
    if result:
        query = query.where(AccessLog.result == result)
    rows = (await db.execute(query.order_by(AccessLog.accessed_at.desc(), AccessLog.log_id.desc())
                             .offset(offset).limit(limit + 1))).all()
    items = []
    for log, name in rows[:limit]:
        action = {'progress': 'Viewed progress', 'readings': 'Viewed readings'}.get(
            log.endpoint.rsplit('/', 1)[-1], 'Access check')
        timestamp = log.accessed_at
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        items.append(HistoryEntry(log_id=log.log_id, trainer_name=name,
                                  accessed_at=timestamp, action=action, result=log.result))
    return HistoryPage(items=items, has_more=len(rows) > limit)
