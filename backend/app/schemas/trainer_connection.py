from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TrainerConnectionRequestCreate(BaseModel):
    trainer_id: int = Field(gt=0)


class TrainerConnectionDecision(BaseModel):
    decision: Literal["accept", "decline"]


class TrainerSummary(BaseModel):
    trainer_id: int
    full_name: str
    training_focus: str | None = None

    model_config = ConfigDict(from_attributes=True)


class PendingTrainerRequest(BaseModel):
    request_id: int
    trainer: TrainerSummary
    requested_at: datetime


class ActiveTrainerConnection(BaseModel):
    trainer: TrainerSummary
    access_start: date
    access_end: date


class TrainerConnectionOverview(BaseModel):
    available_trainers: list[TrainerSummary]
    pending_requests: list[PendingTrainerRequest]
    active_trainers: list[ActiveTrainerConnection]


class PendingMemberRequest(BaseModel):
    request_id: int
    user_id: int
    full_name: str
    requested_at: datetime


class ActiveMemberConnection(BaseModel):
    user_id: int
    full_name: str
    email: str
    access_start: date
    access_end: date


class TrainerMemberConnections(BaseModel):
    pending_requests: list[PendingMemberRequest]
    active_members: list[ActiveMemberConnection]


class MemberProgressDay(BaseModel):
    date: date
    steps: int
    calories_kcal: float
    average_heart_rate: float | None = None
    reading_count: int
    heart_rate_count: int
    workouts_count: int
    workout_steps: int
    workout_calories_kcal: float
    workout_distance_km: float


class MemberLatestReading(BaseModel):
    date_time: datetime
    heart_rate_bpm: int | None = None
    steps: int | None = None
    calories_kcal: float | None = None

    model_config = ConfigDict(from_attributes=True)


class TrainerMemberProgress(BaseModel):
    user_id: int
    full_name: str
    email: str
    days: int
    total_steps: int
    total_calories_kcal: float
    average_heart_rate: float | None = None
    readings_count: int
    workouts_count: int
    workout_steps: int
    workout_calories_kcal: float
    workout_distance_km: float
    daily: list[MemberProgressDay]
    latest_reading: MemberLatestReading | None = None


class ConnectionActionResponse(BaseModel):
    status: str
    message: str


class TrainerMemberCommentCreate(BaseModel):
    comment_text: str = Field(min_length=1, max_length=2000)


class TrainerMemberCommentResponse(BaseModel):
    comment_id: int
    user_id: int
    trainer_id: int
    trainer_name: str
    comment_text: str
    created_at: datetime


class TrainerPlanExercise(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    sets: int = Field(default=3, ge=1, le=20)
    reps: str = Field(default="8-12", min_length=1, max_length=30)
    rest_seconds: int = Field(default=60, ge=0, le=900)


class TrainerMemberPlanCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)
    target_date: date | None = None
    frequency_per_week: int = Field(default=3, ge=1, le=14)
    schedule_days: list[Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]] = Field(default_factory=lambda: ["mon", "wed", "fri"], min_length=1, max_length=7)
    exercises: list[TrainerPlanExercise] = Field(default_factory=list, max_length=20)


class TrainerMemberPlanResponse(BaseModel):
    plan_id: int
    user_id: int
    trainer_id: int
    trainer_name: str
    title: str
    description: str
    frequency_per_week: int
    schedule_days: list[Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]]
    completed_sessions: list[date] = Field(default_factory=list)
    exercises: list[TrainerPlanExercise]
    target_date: date | None
    status: Literal["active", "completed"]
    created_at: datetime
    completed_at: datetime | None = None


class TrainerMemberTaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)
    due_date: date | None = None
    priority: Literal["low", "normal", "high"] = "normal"
    category: Literal["workout", "nutrition", "recovery", "measurement", "general"] = "general"


class TrainerMemberTaskResponse(BaseModel):
    task_id: int
    user_id: int
    trainer_id: int
    trainer_name: str
    title: str
    description: str
    due_date: date | None
    priority: Literal["low", "normal", "high"]
    category: Literal["workout", "nutrition", "recovery", "measurement", "general"]
    status: Literal["active", "completed"]
    created_at: datetime
    completed_at: datetime | None = None


class TrainerMemberPlanCompletionResponse(BaseModel):
    plan_id: int
    completed_on: date


class InboxNotification(BaseModel):
    notification_id: str
    kind: str
    title: str
    message: str
    created_at: datetime
    is_read: bool
    priority: str | None = None
    days_remaining: int | None = None

