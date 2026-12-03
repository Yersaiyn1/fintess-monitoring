from fastapi import APIRouter, Depends
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.dashboard import DashboardResponse, GoalTargets
from app.services.dashboard import build_week

router = APIRouter()


@router.get(
    "/dashboard",
    response_model=DashboardResponse,
    summary="Aggregated activity of the current user for the last 7 days",
)
async def get_dashboard(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> DashboardResponse:
    """The list is ordered oldest -> newest; the last element is today (UTC).

    The user is taken from the access token, so nobody can read another user's data.
    """
    return DashboardResponse(
        user_id=user.user_id,
        goals=GoalTargets.model_validate(user),
        week=await build_week(db, user.user_id),
    )


@router.get("/goals", response_model=GoalTargets)
async def get_goals(user: User = Depends(get_current_user)) -> User:
    return user


@router.put("/goals", response_model=GoalTargets)
async def save_goals(
    targets: GoalTargets,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GoalTargets:
    await db.execute(update(User).where(User.user_id == user.user_id).values(**targets.model_dump()))
    await db.commit()
    return targets
