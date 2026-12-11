"""Daily practice set management endpoints."""
from datetime import date
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.exercises import serialize_exercise
from app.database.session import get_db
from app.models import Assignment, DailyPracticeItem, DailyPracticeSet, User
from app.repositories import ExerciseRepository, PracticeRepository
from app.schemas import (
    DailyPracticeCreate,
    DailyPracticeItemResponse,
    DailyPracticeItemUpdate,
    DailyPracticeSetListResponse,
    DailyPracticeSetResponse,
)
from app.security import get_current_user, require_therapist, verify_patient_access

router = APIRouter(prefix="/practice", tags=["practice"])


def _serialize_practice_set(practice_set: DailyPracticeSet) -> DailyPracticeSetResponse:
    items = [
        DailyPracticeItemResponse(
            id=item.id,
            practice_set_id=item.practice_set_id,
            exercise_id=item.exercise_id,
            assignment_id=item.assignment_id,
            order_index=item.order_index,
            target_repetitions=item.target_repetitions,
            completed_repetitions=item.completed_repetitions,
            status=item.status,
            exercise=serialize_exercise(item.exercise) if item.exercise else None,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )
        for item in practice_set.items
    ]
    return DailyPracticeSetResponse(
        id=practice_set.id,
        patient_id=practice_set.patient_id,
        practice_date=practice_set.practice_date,
        title=practice_set.title,
        status=practice_set.status,
        created_by_user_id=practice_set.created_by_user_id,
        items=items,
        created_at=practice_set.created_at,
        updated_at=practice_set.updated_at,
    )


@router.get("/daily", response_model=DailyPracticeSetListResponse)
def list_daily_practice_sets(
    patient_id: uuid.UUID | None = Query(default=None),
    practice_date: date | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyPracticeSetListResponse:
    if patient_id is not None:
        verify_patient_access(db, patient_id, current_user)
    sets, total = PracticeRepository(db).list_for_user(
        current_user,
        patient_id=patient_id,
        practice_date=practice_date,
        skip=skip,
        limit=limit,
    )
    return DailyPracticeSetListResponse(
        items=[_serialize_practice_set(s) for s in sets],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post("/daily", response_model=DailyPracticeSetResponse, status_code=status.HTTP_201_CREATED)
def create_daily_practice_set(
    payload: DailyPracticeCreate,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> DailyPracticeSetResponse:
    verify_patient_access(db, payload.patient_id, current_user)
    repo = PracticeRepository(db)
    existing = repo.get_by_patient_and_date(payload.patient_id, payload.practice_date)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A daily practice set already exists for {payload.practice_date.isoformat()}.",
        )

    ex_repo = ExerciseRepository(db)
    practice_items: list[DailyPracticeItem] = []
    for idx, entry in enumerate(payload.items):
        exercise = ex_repo.get_by_id(entry.exercise_id)
        if exercise is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Exercise {entry.exercise_id} not found.",
            )
        if exercise.status not in ("APPROVED", "ASSIGNED"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Exercise '{exercise.title}' must be approved before adding to daily practice.",
            )
        if entry.assignment_id is not None:
            assignment = db.get(Assignment, entry.assignment_id)
            if assignment is None or assignment.patient_id != payload.patient_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Assignment does not belong to the target patient.",
                )
        practice_items.append(
            DailyPracticeItem(
                exercise_id=exercise.id,
                assignment_id=entry.assignment_id,
                order_index=idx,
                target_repetitions=entry.target_repetitions,
                completed_repetitions=0,
                status="PENDING",
            )
        )

    practice_set = DailyPracticeSet(
        patient_id=payload.patient_id,
        practice_date=payload.practice_date,
        title=payload.title.strip(),
        status="ACTIVE",
        created_by_user_id=current_user.id,
        items=practice_items,
    )
    saved = repo.save(practice_set)
    return _serialize_practice_set(saved)


@router.get("/daily/{practice_set_id}", response_model=DailyPracticeSetResponse)
def get_daily_practice_set(
    practice_set_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyPracticeSetResponse:
    practice_set = PracticeRepository(db).get_by_id(practice_set_id)
    if practice_set is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Daily practice set not found."
        )
    verify_patient_access(db, practice_set.patient_id, current_user)
    return _serialize_practice_set(practice_set)


@router.patch("/daily/{practice_set_id}/items/{item_id}", response_model=DailyPracticeSetResponse)
def update_daily_practice_item(
    practice_set_id: uuid.UUID,
    item_id: uuid.UUID,
    payload: DailyPracticeItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyPracticeSetResponse:
    repo = PracticeRepository(db)
    practice_set = repo.get_by_id(practice_set_id)
    if practice_set is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Daily practice set not found."
        )
    verify_patient_access(db, practice_set.patient_id, current_user)

    target_item = next((item for item in practice_set.items if item.id == item_id), None)
    if target_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Daily practice item not found."
        )

    if payload.increment_repetition:
        target_item.completed_repetitions = min(
            target_item.target_repetitions, target_item.completed_repetitions + 1
        )
    elif payload.completed_repetitions is not None:
        target_item.completed_repetitions = min(
            target_item.target_repetitions, payload.completed_repetitions
        )

    if payload.status is not None:
        target_item.status = payload.status
    elif payload.increment_repetition or payload.completed_repetitions is not None:
        if target_item.completed_repetitions >= target_item.target_repetitions:
            target_item.status = "COMPLETED"
        elif target_item.completed_repetitions > 0:
            target_item.status = "IN_PROGRESS"

    if all(item.status == "COMPLETED" for item in practice_set.items):
        practice_set.status = "COMPLETED"
    else:
        practice_set.status = "ACTIVE"

    saved = repo.save(practice_set)
    return _serialize_practice_set(saved)
