from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Integer, JSON, SmallInteger, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TrainerMemberPlan(Base):
    __tablename__ = "Trainer_Member_Plans"
    __table_args__ = (CheckConstraint("status IN ('active', 'completed')", name="ck_trainer_member_plan_status"),)

    plan_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trainer_id: Mapped[int] = mapped_column(Integer, ForeignKey("Trainers.trainer_id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("Users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    frequency_per_week: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=3, server_default="3")
    schedule_days: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=lambda: ["mon", "wed", "fri"], server_default=text("'[\"mon\",\"wed\",\"fri\"]'"))
    exercises: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list, server_default=text("'[]'"))
    target_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active", server_default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
