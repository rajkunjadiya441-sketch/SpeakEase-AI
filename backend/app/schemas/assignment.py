"""Assignment Pydantic schemas."""
from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.exercise import ExerciseResponse
from app.schemas.target import TargetResponse

AssignmentStatus = Literal["PENDING", "IN_PROGRESS", "COMPLETED", "ARCHIVED"]


class AssignmentCreate(BaseModel):
    patient_id: uuid.UUID
    exercise_id: uuid.UUID
    due_date: datetime | None = None
    repetitions: int = Field(default=3, ge=1, le=50)


class AssignmentUpdate(BaseModel):
    due_date: datetime | None = None
    repetitions: int | None = Field(default=None, ge=1, le=50)
    completed_repetitions: int | None = Field(default=None, ge=0, le=50)
    status: AssignmentStatus | None = None
    increment_repetition: bool = False


class AssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    patient_id: uuid.UUID
    exercise_id: uuid.UUID
    assigned_by_user_id: uuid.UUID | None = None
    assigned_at: datetime
    due_date: datetime | None = None
    repetitions: int
    completed_repetitions: int
    status: str
    exercise: ExerciseResponse | None = None
    target: TargetResponse | None = None
    created_at: datetime
    updated_at: datetime


class AssignmentListResponse(BaseModel):
    items: list[AssignmentResponse]
    total: int
    skip: int
    limit: int
