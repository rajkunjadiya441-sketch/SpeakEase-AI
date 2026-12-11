"""Daily practice set and item Pydantic schemas."""
from datetime import date, datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.exercise import ExerciseResponse

DailySetStatus = Literal["ACTIVE", "COMPLETED", "ARCHIVED"]
DailyItemStatus = Literal["PENDING", "IN_PROGRESS", "COMPLETED"]


class DailyPracticeItemInput(BaseModel):
    exercise_id: uuid.UUID
    assignment_id: uuid.UUID | None = None
    target_repetitions: int = Field(default=3, ge=1, le=50)


class DailyPracticeCreate(BaseModel):
    patient_id: uuid.UUID
    practice_date: date = Field(default_factory=date.today)
    title: str = Field(default="Daily Practice Set", min_length=1, max_length=255)
    items: list[DailyPracticeItemInput] = Field(min_length=1, max_length=25)


class DailyPracticeItemUpdate(BaseModel):
    completed_repetitions: int | None = Field(default=None, ge=0, le=50)
    status: DailyItemStatus | None = None
    increment_repetition: bool = False


class DailyPracticeItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    practice_set_id: uuid.UUID
    exercise_id: uuid.UUID
    assignment_id: uuid.UUID | None = None
    order_index: int
    target_repetitions: int
    completed_repetitions: int
    status: str
    exercise: ExerciseResponse | None = None
    created_at: datetime
    updated_at: datetime


class DailyPracticeSetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    patient_id: uuid.UUID
    practice_date: date
    title: str
    status: str
    created_by_user_id: uuid.UUID | None = None
    items: list[DailyPracticeItemResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class DailyPracticeSetListResponse(BaseModel):
    items: list[DailyPracticeSetResponse]
    total: int
    skip: int
    limit: int
