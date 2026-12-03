"""Member-initiated trainer connection requests and member consent controls."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.trainer import Trainer
from app.models.trainer_access import TrainerAccess
from app.models.trainer_connection_request import TrainerConnectionRequest
from app.models.user import User
from app.models.trainer_member_comment import TrainerMemberComment
from app.models.trainer_member_plan import TrainerMemberPlan
from app.models.trainer_member_plan_completion import TrainerMemberPlanCompletion
from app.models.trainer_member_task import TrainerMemberTask
from app.schemas.trainer_connection import TrainerMemberCommentResponse, TrainerMemberPlanCompletionResponse, TrainerMemberPlanResponse, TrainerMemberTaskResponse
from app.schemas.trainer_connection import (
    ActiveTrainerConnection,
    ConnectionActionResponse,
    PendingTrainerRequest,
    TrainerConnectionOverview,
    TrainerConnectionRequestCreate,
    TrainerSummary,
)

router = APIRouter()


@router.get("/comments", response_model=list[TrainerMemberCommentResponse])
async def get_member_trainer_comments(
    member: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
):
    rows = await db.execute(
        select(TrainerMemberComment, Trainer.full_name)
        .join(Trainer, Trainer.trainer_id == TrainerMemberComment.trainer_id)
        .where(TrainerMemberComment.user_id == member.user_id)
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


@router.get("/plans", response_model=list[TrainerMemberPlanResponse])
async def get_my_trainer_plans(
    member: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
):
    rows = await db.execute(
        select(TrainerMemberPlan, Trainer.full_name)
        .join(Trainer, Trainer.trainer_id == TrainerMemberPlan.trainer_id)
        .where(TrainerMemberPlan.user_id == member.user_id)
        .order_by(TrainerMemberPlan.status, TrainerMemberPlan.target_date, TrainerMemberPlan.created_at.desc())
    )
    plan_rows = rows.all()
    plan_ids = [plan.plan_id for plan, _ in plan_rows]
    completion_rows = await db.execute(
        select(TrainerMemberPlanCompletion.plan_id, TrainerMemberPlanCompletion.completed_on)
        .where(TrainerMemberPlanCompletion.plan_id.in_(plan_ids))
        .order_by(TrainerMemberPlanCompletion.completed_on)
    ) if plan_ids else None
    completed_by_plan: dict[int, list] = {}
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


@router.get("/tasks", response_model=list[TrainerMemberTaskResponse])
async def get_my_trainer_tasks(member: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = await db.execute(
        select(TrainerMemberTask, Trainer.full_name)
        .join(Trainer, Trainer.trainer_id == TrainerMemberTask.trainer_id)
        .where(TrainerMemberTask.user_id == member.user_id)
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


@router.post("/tasks/{task_id}/complete", response_model=TrainerMemberTaskResponse)
async def complete_my_trainer_task(
    task_id: int, member: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
):
    task = await db.get(TrainerMemberTask, task_id)
    if task is None or task.user_id != member.user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Task not found.")
    trainer = await db.get(Trainer, task.trainer_id)
    if task.status != "completed":
        task.status = "completed"
        task.completed_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(task)
    return TrainerMemberTaskResponse(
        task_id=task.task_id, user_id=task.user_id, trainer_id=task.trainer_id,
        trainer_name=trainer.full_name if trainer else "Trainer", title=task.title,
        description=task.description, due_date=task.due_date, priority=task.priority,
        category=task.category,
        status=task.status, created_at=task.created_at, completed_at=task.completed_at,
    )


@router.post("/plans/{plan_id}/complete", response_model=TrainerMemberPlanResponse)
async def complete_my_trainer_plan(
    plan_id: int, member: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
):
    plan = await db.get(TrainerMemberPlan, plan_id)
    if plan is None or plan.user_id != member.user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Training plan not found.")
    trainer = await db.get(Trainer, plan.trainer_id)
    if plan.status != "completed":
        plan.status = "completed"
        plan.completed_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(plan)
    return TrainerMemberPlanResponse(
        plan_id=plan.plan_id, user_id=plan.user_id, trainer_id=plan.trainer_id,
        trainer_name=trainer.full_name if trainer else "Trainer", title=plan.title,
        description=plan.description, frequency_per_week=plan.frequency_per_week,
        schedule_days=plan.schedule_days, completed_sessions=[], exercises=plan.exercises,
        target_date=plan.target_date, status=plan.status,
        created_at=plan.created_at, completed_at=plan.completed_at,
    )


@router.post("/plans/{plan_id}/sessions/complete", response_model=TrainerMemberPlanCompletionResponse)
async def complete_my_trainer_plan_session(
    plan_id: int, member: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
):
    plan = await db.get(TrainerMemberPlan, plan_id)
    if plan is None or plan.user_id != member.user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Training plan not found.")
    today = await db.scalar(select(func.current_date()))
    weekdays = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
    if weekdays[today.weekday()] not in plan.schedule_days:
        raise HTTPException(status.HTTP_409_CONFLICT, "This plan has no workout scheduled for today.")
    db.add(TrainerMemberPlanCompletion(plan_id=plan_id, completed_on=today))
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Today's workout is already marked complete.")
    return TrainerMemberPlanCompletionResponse(plan_id=plan_id, completed_on=today)


@router.get("", response_model=TrainerConnectionOverview)
async def get_member_connections(
    member: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
):
    today = func.current_date()
    available_result = await db.execute(
        select(Trainer).where(
            Trainer.email.is_not(None), Trainer.password_hash.is_not(None)
        ).order_by(Trainer.full_name)
    )
    pending_result = await db.execute(
        select(TrainerConnectionRequest, Trainer)
        .join(Trainer, Trainer.trainer_id == TrainerConnectionRequest.trainer_id)
        .where(
            TrainerConnectionRequest.user_id == member.user_id,
            TrainerConnectionRequest.status == "pending",
        )
        .order_by(TrainerConnectionRequest.requested_at)
    )
    active_result = await db.execute(
        select(TrainerAccess, Trainer)
        .join(Trainer, Trainer.trainer_id == TrainerAccess.trainer_id)
        .where(
            TrainerAccess.user_id == member.user_id,
            TrainerAccess.access_start <= today,
            TrainerAccess.access_end > today,
        )
        .order_by(Trainer.full_name)
    )
    return TrainerConnectionOverview(
        available_trainers=[TrainerSummary.model_validate(row) for row in available_result.scalars()],
        pending_requests=[
            PendingTrainerRequest(
                request_id=request.request_id,
                trainer=TrainerSummary.model_validate(trainer),
                requested_at=request.requested_at,
            )
            for request, trainer in pending_result.all()
        ],
        active_trainers=[
            ActiveTrainerConnection(
                trainer=TrainerSummary.model_validate(trainer),
                access_start=access.access_start,
                access_end=access.access_end,
            )
            for access, trainer in active_result.all()
        ],
    )


@router.post("/requests", response_model=ConnectionActionResponse, status_code=status.HTTP_201_CREATED)
async def request_trainer_connection(
    payload: TrainerConnectionRequestCreate,
    member: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trainer = await db.get(Trainer, payload.trainer_id)
    if trainer is None or not trainer.email or not trainer.password_hash:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Verified trainer not found.")

    today = await db.scalar(select(func.current_date()))
    active = await db.execute(
        select(TrainerAccess).where(
            TrainerAccess.user_id == member.user_id,
            TrainerAccess.trainer_id == trainer.trainer_id,
            TrainerAccess.access_start <= today,
            TrainerAccess.access_end > today,
        )
    )
    if active.scalar_one_or_none() is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "You are already connected to this trainer.")

    pending = await db.execute(
        select(TrainerConnectionRequest).where(
            TrainerConnectionRequest.user_id == member.user_id,
            TrainerConnectionRequest.status == "pending",
        ).limit(1)
    )
    if pending.scalar_one_or_none() is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have a pending trainer request.")

    db.add(TrainerConnectionRequest(user_id=member.user_id, trainer_id=trainer.trainer_id))
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A trainer request is already pending.")
    return ConnectionActionResponse(status="pending", message="Connection request sent.")


@router.delete("/requests/{request_id}", response_model=ConnectionActionResponse)
async def cancel_trainer_request(
    request_id: int,
    member: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    request = await db.get(TrainerConnectionRequest, request_id)
    if request is None or request.user_id != member.user_id or request.status != "pending":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pending trainer request not found.")
    request.status = "cancelled"
    request.reviewed_at = datetime.now(timezone.utc)
    await db.commit()
    return ConnectionActionResponse(status="cancelled", message="Trainer request cancelled.")


@router.delete("/{trainer_id}", response_model=ConnectionActionResponse)
async def disconnect_from_trainer(
    trainer_id: int,
    member: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    access = await db.get(TrainerAccess, {"user_id": member.user_id, "trainer_id": trainer_id})
    if access is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trainer connection not found.")
    await db.delete(access)
    await db.commit()
    return ConnectionActionResponse(status="disconnected", message="Trainer disconnected.")
