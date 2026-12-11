"""Exercise, library, approval, and LLM generation Pydantic schemas."""
from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

VALID_EXERCISE_TYPES = {
    "SOUND_REPETITION",
    "SYLLABLE_PRACTICE",
    "WORD_REPETITION",
    "MINIMAL_PAIRS",
    "SENTENCE_READING",
    "CONVERSATIONAL_PRACTICE",
    # Compatibility with existing frontend type IDs
    "REPETITION",
    "FILL_IN_BLANK",
    "ROLE_PLAY",
}

VALID_DIFFICULTIES = {"BEGINNER", "INTERMEDIATE", "ADVANCED"}
VALID_LEVELS = {
    "SOUND",
    "SYLLABLE",
    "WORD",
    "PHRASE",
    "SENTENCE",
    "CONVERSATION",
    "Sound Isolation",
    "Syllable Repetition",
    "Single Word Practice",
    "Short Phrase Context",
    "Full Sentence Fluency",
    "Everyday Conversation",
}
VALID_STATUSES = {"DRAFT", "APPROVED", "REJECTED", "ASSIGNED", "ARCHIVED"}
VALID_TARGET_SOUNDS = {"/sh/", "/th/", "/r/", "/s/", "/l/"}


def normalize_difficulty(value: str) -> str:
    upper = (value or "").strip().upper()
    if upper not in VALID_DIFFICULTIES:
        raise ValueError(f"difficulty must be one of {sorted(VALID_DIFFICULTIES)}")
    return upper


def normalize_exercise_type(value: str) -> str:
    upper = (value or "").strip().upper()
    if upper not in VALID_EXERCISE_TYPES:
        raise ValueError(f"exercise_type must be one of {sorted(VALID_EXERCISE_TYPES)}")
    return upper


def normalize_level(value: str) -> str:
    cleaned = (value or "").strip()
    mapping = {
        "SOUND": "SOUND",
        "SYLLABLE": "SYLLABLE",
        "WORD": "WORD",
        "PHRASE": "PHRASE",
        "SENTENCE": "SENTENCE",
        "CONVERSATION": "CONVERSATION",
        "SOUND ISOLATION": "Sound Isolation",
        "SYLLABLE REPETITION": "Syllable Repetition",
        "SINGLE WORD PRACTICE": "Single Word Practice",
        "SHORT PHRASE CONTEXT": "Short Phrase Context",
        "FULL SENTENCE FLUENCY": "Full Sentence Fluency",
        "EVERYDAY CONVERSATION": "Everyday Conversation",
    }
    key = cleaned.upper()
    if key in mapping:
        return mapping[key]
    raise ValueError(f"Invalid exercise level '{value}'.")


def normalize_target_sound(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip().lower()
    if not cleaned:
        return None
    aliases = {
        "/ʃ/": "/sh/",
        "sh": "/sh/",
        "/sh/": "/sh/",
        "/θ/": "/th/",
        "th": "/th/",
        "/th/": "/th/",
        "/ɹ/": "/r/",
        "r": "/r/",
        "/r/": "/r/",
        "s": "/s/",
        "/s/": "/s/",
        "l": "/l/",
        "/l/": "/l/",
    }
    return aliases.get(cleaned, cleaned)


class ExerciseCreate(BaseModel):
    target_id: uuid.UUID | None = None
    target_sound: str | None = Field(default=None, max_length=50)
    title: str = Field(min_length=1, max_length=255)
    instructions: str = Field(min_length=1, max_length=4000)
    exercise_type: str
    difficulty: str = "BEGINNER"
    level: str = "WORD"
    content: dict[str, Any] = Field(default_factory=dict)
    is_library: bool = False

    @field_validator("difficulty")
    @classmethod
    def check_difficulty(cls, v: str) -> str:
        return normalize_difficulty(v)

    @field_validator("exercise_type")
    @classmethod
    def check_type(cls, v: str) -> str:
        return normalize_exercise_type(v)

    @field_validator("level")
    @classmethod
    def check_level(cls, v: str) -> str:
        return normalize_level(v)

    @field_validator("target_sound")
    @classmethod
    def check_sound(cls, v: str | None) -> str | None:
        return normalize_target_sound(v)


class ExerciseUpdate(BaseModel):
    target_id: uuid.UUID | None = None
    target_sound: str | None = Field(default=None, max_length=50)
    title: str | None = Field(default=None, min_length=1, max_length=255)
    instructions: str | None = Field(default=None, min_length=1, max_length=4000)
    exercise_type: str | None = None
    difficulty: str | None = None
    level: str | None = None
    content: dict[str, Any] | None = None

    @field_validator("difficulty")
    @classmethod
    def check_difficulty(cls, v: str | None) -> str | None:
        return normalize_difficulty(v) if v is not None else None

    @field_validator("exercise_type")
    @classmethod
    def check_type(cls, v: str | None) -> str | None:
        return normalize_exercise_type(v) if v is not None else None

    @field_validator("level")
    @classmethod
    def check_level(cls, v: str | None) -> str | None:
        return normalize_level(v) if v is not None else None

    @field_validator("target_sound")
    @classmethod
    def check_sound(cls, v: str | None) -> str | None:
        return normalize_target_sound(v)


class ExerciseRejectRequest(BaseModel):
    reason: str = Field(default="", max_length=2000)


class ExerciseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    target_id: uuid.UUID | None = None
    patient_id: uuid.UUID | None = None
    created_by_user_id: uuid.UUID | None = None
    target_sound: str | None = None
    title: str
    instructions: str
    exercise_type: str
    difficulty: str
    level: str
    content: dict[str, Any]
    generation_source: str
    status: str
    is_library: bool
    approved_by_user_id: uuid.UUID | None = None
    approved_at: datetime | None = None
    rejected_by_user_id: uuid.UUID | None = None
    rejected_at: datetime | None = None
    rejection_reason: str | None = None
    created_at: datetime
    updated_at: datetime


class ExerciseListResponse(BaseModel):
    items: list[ExerciseResponse]
    total: int
    skip: int
    limit: int


class ExerciseGenerateRequest(BaseModel):
    target_id: uuid.UUID | None = None
    target_value: str = Field(min_length=1, max_length=500)
    target_type: str = Field(default="SOUND", max_length=50)
    level: str = Field(default="WORD", max_length=100)
    difficulty: str = Field(default="INTERMEDIATE", max_length=50)
    exercise_type: str = Field(default="WORD_REPETITION", max_length=50)
    count: int = Field(default=2, ge=1, le=5)
    example_words: list[str] = Field(default_factory=list)
    therapist_instructions: str = Field(default="", max_length=2000)

    @field_validator("difficulty")
    @classmethod
    def check_difficulty(cls, v: str) -> str:
        return normalize_difficulty(v)

    @field_validator("exercise_type")
    @classmethod
    def check_type(cls, v: str) -> str:
        return normalize_exercise_type(v)

    @field_validator("level")
    @classmethod
    def check_level(cls, v: str) -> str:
        return normalize_level(v)

    @field_validator("example_words", mode="before")
    @classmethod
    def parse_examples(cls, v):
        if v is None:
            return []
        if isinstance(v, str):
            return [item.strip() for item in v.split(",") if item.strip()]
        return [str(item).strip() for item in v if str(item).strip()]


class GeneratedExerciseContent(BaseModel):
    items: list[str] = Field(min_length=1)
    prompt: str | None = None
    phonetic: str | None = None
    exampleWords: list[str] | None = None
    referenceSentence: str | None = None


class GeneratedExerciseItem(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    target_sound: str = Field(min_length=1, max_length=50)
    level: str
    difficulty: str
    exercise_type: str
    instructions: str = Field(min_length=3, max_length=4000)
    content: GeneratedExerciseContent

    @field_validator("difficulty")
    @classmethod
    def check_difficulty(cls, v: str) -> str:
        return normalize_difficulty(v)

    @field_validator("exercise_type")
    @classmethod
    def check_type(cls, v: str) -> str:
        return normalize_exercise_type(v)

    @field_validator("level")
    @classmethod
    def check_level(cls, v: str) -> str:
        return normalize_level(v)


class GeneratedExercisesPayload(BaseModel):
    exercises: list[GeneratedExerciseItem] = Field(min_length=1)


class ExerciseGenerateResponse(BaseModel):
    exercises: list[ExerciseResponse]
    skipped_duplicates: int = 0
