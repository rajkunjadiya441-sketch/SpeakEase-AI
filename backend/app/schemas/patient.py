"""Patient Pydantic schemas."""
from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

PatientStatus = Literal["Active", "Needs Attention", "New", "Inactive", "Archived"]


class PatientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    phone: str = Field(default="", max_length=50)
    status: PatientStatus = "Active"
    notes: str = Field(default="", max_length=5000)


class PatientUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)
    status: PatientStatus | None = None
    notes: str | None = Field(default=None, max_length=5000)


class PatientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    therapist_id: uuid.UUID
    user_id: uuid.UUID | None = None
    name: str
    email: str
    phone: str
    status: str
    notes: str
    last_practice_date: datetime | None = None
    is_archived: bool = False
    assigned_targets_count: int = 0
    active_exercises_count: int = 0
    created_at: datetime
    updated_at: datetime


class PatientListResponse(BaseModel):
    items: list[PatientResponse]
    total: int
    skip: int
    limit: int
