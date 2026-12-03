"""
Trainer-facing endpoint for member health data currently shared with a trainer.

ALL endpoints MUST use the `get_verified_trainer` dependency which enforces
the access_end > now() check in SQL — no endpoint can bypass it.
"""
import logging
from typing import List, Optional
from datetime import date, datetime, timedelta, timezone
from sqlalchemy.exc import IntegrityError

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import Date, cast, select, and_, func

from app.api.deps import get_verified_trainer
from app.api.deps import get_current_trainer
from app.db.session import get_db
from app.models.health_reading import HealthReading
from app.models.device import Device
from app.models.trainer import Trainer
from app.models.trainer_access import TrainerAccess
from app.models.trainer_connection_request import TrainerConnectionRequest
from app.models.trainer_member_comment import TrainerMemberComment
from app.models.trainer_member_plan import TrainerMemberPlan
from app.models.trainer_member_plan_completion import TrainerMemberPlanCompletion
from app.models.trainer_member_task import TrainerMemberTask
from app.models.user import User
from app.models.workout import Workout
from app.schemas.health_reading import HealthReadingResponse
from app.schemas.trainer_connection import (
    ActiveMemberConnection,
    ConnectionActionResponse,
    MemberLatestReading,
    MemberProgressDay,
    PendingMemberRequest,
    TrainerConnectionDecision,
    TrainerMemberProgress,
    TrainerMemberConnections,
    TrainerMemberCommentCreate,
    TrainerMemberCommentResponse,
    TrainerMemberPlanCreate,
    TrainerMemberPlanResponse,
    TrainerMemberTaskCreate,
    TrainerMemberTaskResponse,
    TrainerMemberPlanCompletionResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/connections", response_model=TrainerMemberConnections)
async def get_trainer_connections(
    trainer: Trainer = Depends(get_current_trainer),
    db: AsyncSession = Depends(get_db),
):
    """Show pending member requests and currently active member connections."""
    today = func.current_date()
    pending_result = await db.execute(
        select(TrainerConnectionRequest, User)
        .join(User, User.user_id == TrainerConnectionRequest.user_id)
        .where(
            TrainerConnectionRequest.trainer_id == trainer.trainer_id,
            TrainerConnectionRequest.status == "pending",
        )
        .order_by(TrainerConnectionRequest.requested_at)
    )
    active_result = await db.execute(
        select(TrainerAccess, User)
        .join(User, User.user_id == TrainerAccess.user_id)
        .where(
            TrainerAccess.trainer_id == trainer.trainer_id,
            TrainerAccess.access_start <= today,
            TrainerAccess.access_end > today,
        )
        .order_by(User.full_name)
    )
    return TrainerMemberConnections(
        pending_requests=[
            PendingMemberRequest(
                request_id=request.request_id,
                user_id=member.user_id,
                full_name=member.full_name,
                requested_at=request.requested_at,
            )
            for request, member in pending_result.all()
        ],
        active_members=[
            ActiveMemberConnection(
                user_id=member.user_id,
                full_name=member.full_name,
                email=member.email,
                access_start=access.access_start,
                access_end=access.access_end,
            )
            for access, member in active_result.all()
        ],
    )


@router.post("/connections/requests/{request_id}/decision", response_model=ConnectionActionResponse)
async def review_connection_request(
    request_id: int,
    decision: TrainerConnectionDecision,
    trainer: Trainer = Depends(get_current_trainer),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(TrainerConnectionRequest)
        .where(TrainerConnectionRequest.request_id == request_id)
        .with_for_update()
    )
    request = result.scalar_one_or_none()
    if request is None or request.trainer_id != trainer.trainer_id or request.status != "pending":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pending connection request not found.")

    request.reviewed_at = datetime.now(timezone.utc)
    if decision.decision == "decline":
        request.status = "declined"
        await db.commit()
        return ConnectionActionResponse(status="declined", message="Connection request declined.")

    today = await db.scalar(select(func.current_date()))
    access = await db.get(
        TrainerAccess,
        {"user_id": request.user_id, "trainer_id": trainer.trainer_id},
    )
    end_date = today + timedelta(days=90)
    if access is None:
        access = TrainerAccess(
            user_id=request.user_id,
            trainer_id=trainer.trainer_id,
            access_start=today,
            access_end=end_date,
        )
        db.add(access)
    else:
        access.access_start = today
        access.access_end = end_date
        access.reminder_read_for = None
    request.status = "accepted"
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Could not activate this connection. Refresh and try again.")
    return ConnectionActionResponse(status="accepted", message="Member connected for 90 days.")


@router.delete("/connections/{user_id}", response_model=ConnectionActionResponse)
async def disconnect_member(
    user_id: int,
    trainer: Trainer = Depends(get_current_trainer),
    db: AsyncSession = Depends(get_db),
):
    access = await db.get(
        TrainerAccess,
        {"user_id": user_id, "trainer_id": trainer.trainer_id},
    )
    if access is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member connection not found.")
    await db.delete(access)
    await db.commit()
    return ConnectionActionResponse(status="disconnected", message="Member disconnected.")


@router.get("/members/{user_id}/progress", response_model=TrainerMemberProgress)
async def get_member_progress(
    user_id: int,
    days: int = Query(7, ge=7, le=30),
    access: dict = Depends(get_verified_trainer),
):
    """Return a member's recent health readings and completed workout totals."""
    db: AsyncSession = access["db"]
    member = await db.get(User, user_id)
    if member is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Member not found.")

    today = await db.scalar(select(func.current_date()))
    if today is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Could not determine the current date.")
    first_day = today - timedelta(days=days - 1)
    cutoff = datetime.combine(first_day, datetime.min.time(), timezone.utc)
    reading_date = cast(HealthReading.date_time, Date)
    reading_rows = (await db.execute(
        select(
            reading_date.label("date"),
            func.coalesce(func.sum(HealthReading.steps), 0).label("steps"),
            func.coalesce(func.sum(HealthReading.calories_kcal), 0).label("calories"),
            func.avg(HealthReading.heart_rate_bpm).label("average_heart_rate"),
            func.count(HealthReading.reading_id).label("reading_count"),
            func.count(HealthReading.heart_rate_bpm).label("heart_rate_count"),
        )
        .join(Device, Device.device_id == HealthReading.device_id)
        .where(Device.user_id == user_id, HealthReading.date_time >= cutoff)
        .group_by(reading_date)
        .order_by(reading_date)
    )).all()
    workout_rows = (await db.execute(
        select(
            cast(Workout.started_at, Date).label("date"),
            func.count(Workout.workout_id).label("workouts_count"),
            func.coalesce(func.sum(Workout.steps), 0).label("steps"),
            func.coalesce(func.sum(Workout.calories_kcal), 0).label("calories"),
            func.coalesce(func.sum(Workout.distance_km), 0).label("distance"),
        )
        .where(
            Workout.user_id == user_id,
            Workout.ended_at.is_not(None),
            Workout.started_at >= cutoff,
        )
        .group_by(cast(Workout.started_at, Date))
    )).all()

    by_day: dict[date, dict] = {}
    for row in reading_rows:
        by_day[row.date] = {
            "steps": int(row.steps or 0),
            "calories_kcal": float(row.calories or 0),
            "average_heart_rate": round(float(row.average_heart_rate), 1) if row.average_heart_rate is not None else None,
            "reading_count": int(row.reading_count),
            "heart_rate_count": int(row.heart_rate_count),
            "workouts_count": 0,
            "workout_steps": 0,
            "workout_calories_kcal": 0.0,
            "workout_distance_km": 0.0,
        }
    for row in workout_rows:
        day = by_day.setdefault(row.date, {
            "steps": 0, "calories_kcal": 0.0, "average_heart_rate": None,
            "reading_count": 0, "heart_rate_count": 0, "workouts_count": 0,
            "workout_steps": 0, "workout_calories_kcal": 0.0, "workout_distance_km": 0.0,
        })
        day["workouts_count"] = int(row.workouts_count)
        day["workout_steps"] = int(row.steps or 0)
        day["workout_calories_kcal"] = float(row.calories or 0)
        day["workout_distance_km"] = float(row.distance or 0)

    daily = [
        MemberProgressDay(date=first_day + timedelta(days=offset), **by_day.get(
            first_day + timedelta(days=offset), {
                "steps": 0, "calories_kcal": 0.0, "average_heart_rate": None,
                "reading_count": 0, "heart_rate_count": 0, "workouts_count": 0,
                "workout_steps": 0, "workout_calories_kcal": 0.0, "workout_distance_km": 0.0,
            }
        ))
        for offset in range(days)
    ]
    readings_count = sum(day.reading_count for day in daily)
    heart_rate_count = sum(day.heart_rate_count for day in daily)
    average_heart_rate = (
        round(sum((day.average_heart_rate or 0) * day.heart_rate_count for day in daily) / heart_rate_count, 1)
        if heart_rate_count else None
    )
    latest = (await db.execute(
        select(HealthReading)
        .join(Device, Device.device_id == HealthReading.device_id)
        .where(Device.user_id == user_id)
        .order_by(HealthReading.date_time.desc())
        .limit(1)
    )).scalar_one_or_none()

    return TrainerMemberProgress(
        user_id=member.user_id,
        full_name=member.full_name,
        email=member.email,
        days=days,
        total_steps=sum(day.steps for day in daily),
        total_calories_kcal=round(sum(day.calories_kcal for day in daily), 1),
        average_heart_rate=average_heart_rate,
        readings_count=readings_count,
        workouts_count=sum(day.workouts_count for day in daily),
        workout_steps=sum(day.workout_steps for day in daily),
        workout_calories_kcal=round(sum(day.workout_calories_kcal for day in daily), 1),
        workout_distance_km=round(sum(day.workout_distance_km for day in daily), 2),
        daily=daily,
        latest_reading=MemberLatestReading.model_validate(latest) if latest else None,
    )


@router.get("/members/{user_id}/comments", response_model=List[TrainerMemberCommentResponse])
async def get_member_comments(
    user_id: int,
    access: dict = Depends(get_verified_trainer),
):
    db: AsyncSession = access["db"]
    rows = await db.execute(
        select(TrainerMemberComment, Trainer.full_name)
        .join(Trainer, Trainer.trainer_id == TrainerMemberComment.trainer_id)
        .where(
            TrainerMemberComment.trainer_id == access["trainer_id"],
            TrainerMemberComment.user_id == user_id,
        )
        .order_by(TrainerMemberComment.created_at.desc(), TrainerMemberComment.comment_id.desc())
    )
    return [
        TrainerMemberCommentResponse(
            comment_id=comment.comment_id,
            user_id=comment.user_id,
            trainer_id=comment.trainer_id,
            trainer_name=name,
            comment_text=comment.comment_text,
            created_at=comment.created_at,
        )
        for comment, name in rows.all()
    ]


@router.post("/members/{user_id}/comments", response_model=TrainerMemberCommentResponse, status_code=status.HTTP_201_CREATED)
async def add_member_comment(
    user_id: int,
    payload: TrainerMemberCommentCreate,
    access: dict = Depends(get_verified_trainer),
):
    db: AsyncSession = access["db"]
    comment_text = payload.comment_text.strip()
    if not comment_text:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Comment cannot be empty.")
    trainer = await db.get(Trainer, access["trainer_id"])
    comment = TrainerMemberComment(
        trainer_id=access["trainer_id"], user_id=user_id, comment_text=comment_text,
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return TrainerMemberCommentResponse(
        comment_id=comment.comment_id,
        user_id=comment.user_id,
        trainer_id=comment.trainer_id,
        trainer_name=trainer.full_name if trainer else "Trainer",
        comment_text=comment.comment_text,
        created_at=comment.created_at,
    )


@router.get("/members/{user_id}/plans", response_model=List[TrainerMemberPlanResponse])
async def get_member_plans(
    user_id: int,
    access: dict = Depends(get_verified_trainer),
):
    db: AsyncSession = access["db"]
    rows = await db.execute(
        select(TrainerMemberPlan, Trainer.full_name)
        .join(Trainer, Trainer.trainer_id == TrainerMemberPlan.trainer_id)
        .where(TrainerMemberPlan.trainer_id == access["trainer_id"], TrainerMemberPlan.user_id == user_id)
        .order_by(TrainerMemberPlan.status, TrainerMemberPlan.target_date, TrainerMemberPlan.created_at.desc())
    )
    plan_rows = rows.all()
    plan_ids = [plan.plan_id for plan, _ in plan_rows]
    completion_rows = await db.execute(
        select(TrainerMemberPlanCompletion.plan_id, TrainerMemberPlanCompletion.completed_on)
        .where(TrainerMemberPlanCompletion.plan_id.in_(plan_ids))
        .order_by(TrainerMemberPlanCompletion.completed_on)
    ) if plan_ids else None
    completed_by_plan: dict[int, list[date]] = {}
    for plan_id, completed_on in (completion_rows.all() if completion_rows else []):
        completed_by_plan.setdefault(plan_id, []).append(completed_on)
    return [
        TrainerMemberPlanResponse(
            plan_id=plan.plan_id, user_id=plan.user_id, trainer_id=plan.trainer_id,
            trainer_name=trainer_name, title=plan.title, description=plan.description,
            frequency_per_week=plan.frequency_per_week, schedule_days=plan.schedule_days,
            completed_sessions=completed_by_plan.get(plan.plan_id, []), exercises=plan.exercises,
            target_date=plan.target_date, status=plan.status, created_at=plan.created_at,
            completed_at=plan.completed_at,
        )
        for plan, trainer_name in plan_rows
    ]


@router.post("/members/{user_id}/plans", response_model=TrainerMemberPlanResponse, status_code=status.HTTP_201_CREATED)
async def create_member_plan(
    user_id: int,
    payload: TrainerMemberPlanCreate,
    access: dict = Depends(get_verified_trainer),
):
    db: AsyncSession = access["db"]
    title = payload.title.strip()
    if not title:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Plan title cannot be empty.")
    today = await db.scalar(select(func.current_date()))
    if payload.target_date is not None and payload.target_date < today:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Target date cannot be in the past.")
    trainer = await db.get(Trainer, access["trainer_id"])
    plan = TrainerMemberPlan(
        trainer_id=access["trainer_id"], user_id=user_id, title=title,
        description=payload.description.strip(), target_date=payload.target_date,
        frequency_per_week=payload.frequency_per_week,
        schedule_days=payload.schedule_days,
        exercises=[exercise.model_dump() for exercise in payload.exercises],
    )
    db.add(plan)
    await db.commit()
    await db.refresh(plan)
    return TrainerMemberPlanResponse(
        plan_id=plan.plan_id, user_id=plan.user_id, trainer_id=plan.trainer_id,
        trainer_name=trainer.full_name if trainer else "Trainer", title=plan.title,
        description=plan.description, frequency_per_week=plan.frequency_per_week,
        schedule_days=plan.schedule_days, completed_sessions=[],
        exercises=plan.exercises, target_date=plan.target_date, status=plan.status,
        created_at=plan.created_at, completed_at=plan.completed_at,
    )


@router.delete("/members/{user_id}/plans/{plan_id}", response_model=ConnectionActionResponse)
async def delete_member_plan(
    user_id: int,
    plan_id: int,
    access: dict = Depends(get_verified_trainer),
):
    db: AsyncSession = access["db"]
    plan = await db.get(TrainerMemberPlan, plan_id)
    if plan is None or plan.user_id != user_id or plan.trainer_id != access["trainer_id"]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Training plan not found.")
    await db.delete(plan)
    await db.commit()
    return ConnectionActionResponse(status="deleted", message="Training plan deleted.")


@router.post("/members/{user_id}/plans/{plan_id}/sessions/complete", response_model=TrainerMemberPlanCompletionResponse)
async def complete_member_plan_session(
    user_id: int, plan_id: int, access: dict = Depends(get_verified_trainer),
):
    db: AsyncSession = access["db"]
    plan = await db.get(TrainerMemberPlan, plan_id)
    if plan is None or plan.user_id != user_id or plan.trainer_id != access["trainer_id"]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Training plan not found.")
    today = await db.scalar(select(func.current_date()))
    weekdays = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
    if weekdays[today.weekday()] not in plan.schedule_days:
        raise HTTPException(status.HTTP_409_CONFLICT, "This plan has no workout scheduled for today.")
    completion = TrainerMemberPlanCompletion(plan_id=plan_id, completed_on=today)
    db.add(completion)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Today's workout is already marked complete.")
    return TrainerMemberPlanCompletionResponse(plan_id=plan_id, completed_on=today)


@router.get("/members/{user_id}/tasks", response_model=List[TrainerMemberTaskResponse])
async def get_member_tasks(user_id: int, access: dict = Depends(get_verified_trainer)):
    db: AsyncSession = access["db"]
    rows = await db.execute(
        select(TrainerMemberTask, Trainer.full_name)
        .join(Trainer, Trainer.trainer_id == TrainerMemberTask.trainer_id)
        .where(TrainerMemberTask.trainer_id == access["trainer_id"], TrainerMemberTask.user_id == user_id)
        .order_by(TrainerMemberTask.status, TrainerMemberTask.due_date, TrainerMemberTask.created_at.desc())
    )
    return [
        TrainerMemberTaskResponse(
            task_id=task.task_id, user_id=task.user_id, trainer_id=task.trainer_id,
            trainer_name=name, title=task.title, description=task.description,
            due_date=task.due_date, priority=task.priority, category=task.category, status=task.status,
            created_at=task.created_at, completed_at=task.completed_at,
        )
        for task, name in rows.all()
    ]


@router.post("/members/{user_id}/tasks", response_model=TrainerMemberTaskResponse, status_code=status.HTTP_201_CREATED)
async def create_member_task(
    user_id: int, payload: TrainerMemberTaskCreate, access: dict = Depends(get_verified_trainer),
):
    db: AsyncSession = access["db"]
    title = payload.title.strip()
    if not title:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Task title cannot be empty.")
    today = await db.scalar(select(func.current_date()))
    if payload.due_date is not None and payload.due_date < today:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Task due date cannot be in the past.")
    task = TrainerMemberTask(
        trainer_id=access["trainer_id"], user_id=user_id, title=title,
        description=payload.description.strip(), due_date=payload.due_date,
        priority=payload.priority, category=payload.category,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    trainer = await db.get(Trainer, access["trainer_id"])
    return TrainerMemberTaskResponse(
        task_id=task.task_id, user_id=task.user_id, trainer_id=task.trainer_id,
        trainer_name=trainer.full_name if trainer else "Trainer", title=task.title,
        description=task.description, due_date=task.due_date, priority=task.priority,
        category=task.category,
        status=task.status, created_at=task.created_at, completed_at=task.completed_at,
    )


@router.delete("/members/{user_id}/tasks/{task_id}", response_model=ConnectionActionResponse)
async def delete_member_task(user_id: int, task_id: int, access: dict = Depends(get_verified_trainer)):
    db: AsyncSession = access["db"]
    task = await db.get(TrainerMemberTask, task_id)
    if task is None or task.user_id != user_id or task.trainer_id != access["trainer_id"]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found.")
    await db.delete(task)
    await db.commit()
    return ConnectionActionResponse(status="deleted", message="Task deleted.")


@router.get("/members/{user_id}/readings", response_model=List[HealthReadingResponse])
@router.get("/patients/{user_id}/readings", response_model=List[HealthReadingResponse], include_in_schema=False)
async def get_member_readings(
    user_id: int,
    from_dt: Optional[datetime] = Query(None),
    to_dt: Optional[datetime] = Query(None),
    access: dict = Depends(get_verified_trainer),
):
    """
    Return Health_Readings for a member.
    Access verified in SQL (access_end > now()) by get_verified_trainer dependency.
    Optional date range filtering is also done in SQL.
    """
    db: AsyncSession = access["db"]

    conditions = [Device.user_id == user_id]
    if from_dt:
        conditions.append(HealthReading.date_time >= from_dt)
    if to_dt:
        conditions.append(HealthReading.date_time <= to_dt)

    stmt = (
        select(HealthReading)
        .join(Device, HealthReading.device_id == Device.device_id)
        .where(and_(*conditions))
        .order_by(HealthReading.date_time.desc())
    )

    result = await db.execute(stmt)
    readings = result.scalars().all()
    # Shadow RLS check
    try:
        from app.utils.rls_shadow import log_rls_mismatch
        await log_rls_mismatch(session=db, endpoint="/api/v1/trainer/members/{user_id}/readings", user_id=None, trainer_id=access.get("trainer_id"), stmt=stmt)
    except Exception as exc:
        logger.warning(f"Shadow check failed non-critically: {exc}")
    return readings
