from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class TrainerResponse(BaseModel):
    trainer_id: int
    full_name: str
    training_focus: Optional[str] = None
    qualification_reference: str

    model_config = ConfigDict(from_attributes=True)


class TrainerLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class TrainerIdentityResponse(BaseModel):
    trainer_id: int
    full_name: str
    training_focus: Optional[str] = None
    email: EmailStr
    qualification_reference: str

    model_config = ConfigDict(from_attributes=True)


class TrainerTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    trainer: TrainerIdentityResponse


class TrainerAccessResponse(BaseModel):
    user_id: int
    trainer_id: int
    access_start: date
    access_end: date

    model_config = ConfigDict(from_attributes=True)
