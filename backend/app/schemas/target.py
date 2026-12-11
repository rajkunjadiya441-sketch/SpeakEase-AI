"""Target Pydantic schemas."""
from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

TargetType = Literal["SOUND", "SYLLABLE", "WORD", "PHRASE", "SENTENCE", "EVERYDAY USE"]
TargetDifficulty = Literal["Beginner", "Intermediate", "Advanced", "BEGINNER", "INTERMEDIATE", "ADVANCED"]


def _normalize_examples(value: list[str] | str | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return [str(item).strip() for item in value if str(item).strip()]


class TargetCreate(BaseModel):
    patient_id: uuid.UUID
    target_type: TargetType
    target_value: str = Field(min_length=1, max_length=500)
    language: str = Field(default="English (US)", max_length=100)
    difficulty: TargetDifficulty = "Beginner"
    description: str = Field(default="", max_length=4000)
    examples: list[str] = Field(default_factory=list)
    related_phrases: str = Field(default="", max_length=2000)
    context: str = Field(default="", max_length=4000)
    notes: str = Field(default="", max_length=4000)

    @field_validator("examples", mode="before")
    @classmethod
    def parse_examples(cls, v):
        return _normalize_examples(v)

    @field_validator("target_value")
    @classmethod
    def strip_value(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Target value cannot be empty.")
        return cleaned


class TargetUpdate(BaseModel):
    target_type: TargetType | None = None
    target_value: str | None = Field(default=None, min_length=1, max_length=500)
    language: str | None = Field(default=None, max_length=100)
    difficulty: TargetDifficulty | None = None
    description: str | None = Field(default=None, max_length=4000)
    examples: list[str] | None = None
    related_phrases: str | None = Field(default=None, max_length=2000)
    context: str | None = Field(default=None, max_length=4000)
    notes: str | None = Field(default=None, max_length=4000)

    @field_validator("examples", mode="before")
    @classmethod
    def parse_examples(cls, v):
        if v is None:
            return None
        return _normalize_examples(v)


class TargetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    patient_id: uuid.UUID
    target_type: str
    target_value: str
    language: str
    difficulty: str
    description: str
    examples: list[str]
    related_phrases: str
    context: str
    notes: str
    created_at: datetime
    updated_at: datetime


class TargetListResponse(BaseModel):
    items: list[TargetResponse]
    total: int
    skip: int
    limit: int
