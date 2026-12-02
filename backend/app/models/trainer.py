from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Trainer(Base):
    __tablename__ = "Trainers"

    trainer_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    training_focus: Mapped[str | None] = mapped_column(String(255), nullable=True)
    qualification_reference: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    # Nullable so existing trainer records remain valid until credentials are provisioned.
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
