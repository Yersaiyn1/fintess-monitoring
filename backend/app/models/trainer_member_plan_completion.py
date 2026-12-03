from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TrainerMemberPlanCompletion(Base):
    __tablename__ = "Trainer_Member_Plan_Completions"
    __table_args__ = (UniqueConstraint("plan_id", "completed_on", name="uq_trainer_plan_completion_day"),)

    completion_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[int] = mapped_column(Integer, ForeignKey("Trainer_Member_Plans.plan_id", ondelete="CASCADE"), nullable=False, index=True)
    completed_on: Mapped[date] = mapped_column(Date, nullable=False, server_default=func.current_date())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
