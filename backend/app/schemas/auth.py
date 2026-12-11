"""Authentication and user schemas (never expose password_hash)."""
from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    role: Literal["therapist", "patient"] = "therapist"
    preferences: dict[str, Any] = Field(default_factory=dict)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class DemoSessionRequest(BaseModel):
    role: Literal["therapist", "patient"] = "therapist"
    patient_id: uuid.UUID | None = None


class UserPreferencesUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    preferences: dict[str, Any]


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    role: str
    preferences: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserResponse
