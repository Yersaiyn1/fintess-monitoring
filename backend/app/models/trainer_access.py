from datetime import date

from sqlalchemy import Integer, Date, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TrainerAccess(Base):
    __tablename__ = "Trainer_Access"

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Users.user_id"), primary_key=True
    )
    trainer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("Trainers.trainer_id"), primary_key=True
    )
    access_start: Mapped[object] = mapped_column(Date, nullable=False)
    access_end: Mapped[object] = mapped_column(Date, nullable=False)
    reminder_read_for: Mapped[date | None] = mapped_column(Date, nullable=True)
