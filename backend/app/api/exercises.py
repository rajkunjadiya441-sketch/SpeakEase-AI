"""Exercise CRUD and library filtering endpoints."""
from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Assignment, Exercise, Patient, Target, User
from app.repositories import ExerciseRepository, TargetRepository
from app.schemas import (
    ExerciseCreate,
    ExerciseGenerateRequest,
    ExerciseGenerateResponse,
    ExerciseListResponse,
    ExerciseRejectRequest,
    ExerciseResponse,
    ExerciseUpdate,
)
from app.services.exercise_generation import ExerciseGenerationService
from app.services.llm_provider import BaseLLMProvider, LLMError, get_llm_provider
from app.schemas.exercise import (
    VALID_STATUSES,
    normalize_difficulty,
    normalize_exercise_type,
    normalize_level,
    normalize_target_sound,
)
from app.security import get_current_user, require_therapist, verify_patient_access

router = APIRouter(prefix="/exercises", tags=["exercises"])


def serialize_exercise(exercise: Exercise) -> ExerciseResponse:
    data = ExerciseResponse.model_validate(exercise)
    if exercise.target is not None:
        data.patient_id = exercise.target.patient_id
    return data


def _assert_exercise_access(db: Session, exercise: Exercise, user: User, *, write: bool = False) -> None:
    if user.role == "admin":
        return
    if user.role == "therapist":
        if exercise.target_id is not None:
            target = db.get(Target, exercise.target_id)
            if target is not None:
                verify_patient_access(db, target.patient_id, user, include_archived=True)
                return
        if exercise.is_library and not write:
            return
        if exercise.created_by_user_id == user.id:
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access or modify this exercise.",
        )

    if write:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only therapists can modify exercises.",
        )
    # Patient: can view exercises assigned to them (and approved)
    if exercise.status not in ("APPROVED", "ASSIGNED"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This exercise is not approved for patient access.",
        )
    assigned = db.scalar(
        select(Assignment.id)
        .join(Patient, Assignment.patient_id == Patient.id)
        .where(
            Patient.user_id == user.id,
            Assignment.exercise_id == exercise.id,
        )
        .limit(1)
    )
    if assigned is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this exercise.",
        )


@router.post("", response_model=ExerciseResponse, status_code=status.HTTP_201_CREATED)
def create_exercise(
    payload: ExerciseCreate,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> ExerciseResponse:
    if payload.target_id is not None:
        target = TargetRepository(db).get_by_id(payload.target_id)
        if target is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target not found.")
        verify_patient_access(db, target.patient_id, current_user)
        inferred_sound = payload.target_sound or normalize_target_sound(target.target_value)
    else:
        inferred_sound = payload.target_sound

    exercise = Exercise(
        target_id=payload.target_id,
        created_by_user_id=current_user.id,
        target_sound=inferred_sound,
        title=payload.title.strip(),
        instructions=payload.instructions.strip(),
        exercise_type=payload.exercise_type,
        difficulty=payload.difficulty,
        level=payload.level,
        content=payload.content,
        generation_source="MANUAL",
        status="DRAFT",
        is_library=payload.is_library if payload.target_id is None else False,
    )
    created = ExerciseRepository(db).create(exercise)
    return serialize_exercise(created)


@router.get("", response_model=ExerciseListResponse)
def list_exercises(
    sound: str | None = Query(default=None),
    target_sound: str | None = Query(default=None),
    target_id: uuid.UUID | None = Query(default=None),
    patient_id: uuid.UUID | None = Query(default=None),
    exercise_type: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    level: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    is_library: bool | None = Query(default=None),
    search: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExerciseListResponse:
    if patient_id is not None:
        verify_patient_access(db, patient_id, current_user)

    try:
        norm_sound = normalize_target_sound(sound or target_sound)
        norm_type = normalize_exercise_type(exercise_type) if exercise_type else None
        norm_diff = normalize_difficulty(difficulty) if difficulty else None
        norm_level = normalize_level(level) if level else None
        norm_status = status_filter.strip().upper() if status_filter else None
        if norm_status and norm_status not in VALID_STATUSES:
            raise ValueError(f"status must be one of {sorted(VALID_STATUSES)}")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    items, total = ExerciseRepository(db).list_for_user(
        current_user,
        target_sound=norm_sound,
        target_id=target_id,
        patient_id=patient_id,
        exercise_type=norm_type,
        difficulty=norm_diff,
        level=norm_level,
        status=norm_status,
        is_library=is_library,
        search=search,
        skip=skip,
        limit=limit,
    )
    return ExerciseListResponse(
        items=[serialize_exercise(ex) for ex in items],
        total=total,
        skip=skip,
        limit=limit,
    )


def get_optional_llm_provider() -> BaseLLMProvider | None:
    return None


@router.post("/generate", response_model=ExerciseGenerateResponse, status_code=status.HTTP_201_CREATED)
def generate_exercises(
    payload: ExerciseGenerateRequest,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
    provider: BaseLLMProvider | None = Depends(get_optional_llm_provider),
) -> ExerciseGenerateResponse:
    service = ExerciseGenerationService(db, provider=provider)
    try:
        exercises, skipped = service.generate_and_persist(payload, current_user)
    except LLMError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return ExerciseGenerateResponse(
        exercises=[serialize_exercise(ex) for ex in exercises],
        skipped_duplicates=skipped,
    )


@router.get("/{exercise_id}", response_model=ExerciseResponse)
def get_exercise(
    exercise_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExerciseResponse:
    exercise = ExerciseRepository(db).get_by_id(exercise_id)
    if exercise is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise not found.")
    _assert_exercise_access(db, exercise, current_user, write=False)
    return serialize_exercise(exercise)


@router.put("/{exercise_id}", response_model=ExerciseResponse)
def update_exercise(
    exercise_id: uuid.UUID,
    payload: ExerciseUpdate,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> ExerciseResponse:
    repo = ExerciseRepository(db)
    exercise = repo.get_by_id(exercise_id)
    if exercise is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise not found.")
    _assert_exercise_access(db, exercise, current_user, write=True)

    if payload.target_id is not None:
        target = TargetRepository(db).get_by_id(payload.target_id)
        if target is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target not found.")
        verify_patient_access(db, target.patient_id, current_user)
        exercise.target_id = payload.target_id

    if payload.target_sound is not None:
        exercise.target_sound = payload.target_sound
    if payload.title is not None:
        exercise.title = payload.title.strip()
    if payload.instructions is not None:
        exercise.instructions = payload.instructions.strip()
    if payload.exercise_type is not None:
        exercise.exercise_type = payload.exercise_type
    if payload.difficulty is not None:
        exercise.difficulty = payload.difficulty
    if payload.level is not None:
        exercise.level = payload.level
    if payload.content is not None:
        exercise.content = payload.content

    updated = repo.update(exercise)
    return serialize_exercise(updated)


@router.delete("/{exercise_id}")
def delete_or_archive_exercise(
    exercise_id: uuid.UUID,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> dict:
    repo = ExerciseRepository(db)
    exercise = repo.get_by_id(exercise_id)
    if exercise is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise not found.")
    _assert_exercise_access(db, exercise, current_user, write=True)

    if repo.has_references(exercise_id):
        exercise.status = "ARCHIVED"
        repo.update(exercise)
        return {"success": True, "id": str(exercise_id), "archived": True}

    repo.delete(exercise)
    return {"success": True, "id": str(exercise_id), "archived": False}


@router.patch("/{exercise_id}/approve", response_model=ExerciseResponse)
def approve_exercise(
    exercise_id: uuid.UUID,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> ExerciseResponse:
    repo = ExerciseRepository(db)
    exercise = repo.get_by_id(exercise_id)
    if exercise is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise not found.")
    _assert_exercise_access(db, exercise, current_user, write=True)

    if exercise.status not in ("DRAFT", "REJECTED"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot approve an exercise with status '{exercise.status}'.",
        )

    exercise.status = "APPROVED"
    exercise.approved_by_user_id = current_user.id
    exercise.approved_at = datetime.now(timezone.utc)
    exercise.rejected_by_user_id = None
    exercise.rejected_at = None
    exercise.rejection_reason = None
    updated = repo.update(exercise)
    return serialize_exercise(updated)


@router.patch("/{exercise_id}/reject", response_model=ExerciseResponse)
def reject_exercise(
    exercise_id: uuid.UUID,
    payload: ExerciseRejectRequest | None = None,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> ExerciseResponse:
    repo = ExerciseRepository(db)
    exercise = repo.get_by_id(exercise_id)
    if exercise is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise not found.")
    _assert_exercise_access(db, exercise, current_user, write=True)

    if exercise.status not in ("DRAFT", "APPROVED"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot reject an exercise with status '{exercise.status}'.",
        )

    exercise.status = "REJECTED"
    exercise.rejected_by_user_id = current_user.id
    exercise.rejected_at = datetime.now(timezone.utc)
    exercise.rejection_reason = (payload.reason.strip() if payload and payload.reason else None)
    updated = repo.update(exercise)
    return serialize_exercise(updated)
