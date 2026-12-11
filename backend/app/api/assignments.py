"""Exercise assignment API endpoints."""
from datetime import datetime, timedelta, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.exercises import serialize_exercise
from app.database.session import get_db
from app.models import Assignment, Target, User
from app.repositories import AssignmentRepository, ExerciseRepository
from app.schemas import (
    AssignmentCreate,
    AssignmentListResponse,
    AssignmentResponse,
    AssignmentUpdate,
    TargetResponse,
)
from app.security import get_current_user, require_therapist, verify_patient_access

router = APIRouter(prefix="/assignments", tags=["assignments"])


def _serialize_assignment(assignment: Assignment, db: Session) -> AssignmentResponse:
    ex_resp = serialize_exercise(assignment.exercise) if assignment.exercise else None
    target_resp = None
    if assignment.exercise and assignment.exercise.target_id:
        target = assignment.exercise.target or db.get(Target, assignment.exercise.target_id)
        if target is not None:
            target_resp = TargetResponse.model_validate(target)
    return AssignmentResponse(
        id=assignment.id,
        patient_id=assignment.patient_id,
        exercise_id=assignment.exercise_id,
        assigned_by_user_id=assignment.assigned_by_user_id,
        assigned_at=assignment.assigned_at,
        due_date=assignment.due_date,
        repetitions=assignment.repetitions,
        completed_repetitions=assignment.completed_repetitions,
        status=assignment.status,
        exercise=ex_resp,
        target=target_resp,
        created_at=assignment.created_at,
        updated_at=assignment.updated_at,
    )


@router.post("", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
def create_assignment(
    payload: AssignmentCreate,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> AssignmentResponse:
    verify_patient_access(db, payload.patient_id, current_user)

    ex_repo = ExerciseRepository(db)
    exercise = ex_repo.get_by_id(payload.exercise_id)
    if exercise is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise not found.")

    if not exercise.is_library and exercise.created_by_user_id != current_user.id:
        if exercise.target is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access to exercise denied.")
        verify_patient_access(db, exercise.target.patient_id, current_user)

    if exercise.status not in ("APPROVED", "ASSIGNED"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only approved exercises can be assigned (current status: {exercise.status}).",
        )

    if exercise.target_id is not None and exercise.target is not None:
        if exercise.target.patient_id != payload.patient_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This target-specific exercise belongs to a different patient.",
            )

    now = datetime.now(timezone.utc)
    due_date = payload.due_date
    if due_date is not None:
        cmp_due = due_date if due_date.tzinfo else due_date.replace(tzinfo=timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        if cmp_due < today_start:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Due date must be today or later.",
            )
    else:
        due_date = now + timedelta(days=7)

    assignment = Assignment(
        patient_id=payload.patient_id,
        exercise_id=exercise.id,
        assigned_by_user_id=current_user.id,
        assigned_at=now,
        due_date=due_date,
        repetitions=payload.repetitions,
        completed_repetitions=0,
        status="PENDING",
    )
    created = AssignmentRepository(db).create_with_exercise_update(assignment, exercise)
    return _serialize_assignment(created, db)


@router.get("", response_model=AssignmentListResponse)
def list_assignments(
    patient_id: uuid.UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssignmentListResponse:
    if patient_id is not None:
        verify_patient_access(db, patient_id, current_user)
    items, total = AssignmentRepository(db).list_for_user(
        current_user,
        patient_id=patient_id,
        status=status_filter,
        skip=skip,
        limit=limit,
    )
    return AssignmentListResponse(
        items=[_serialize_assignment(item, db) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{assignment_id}", response_model=AssignmentResponse)
def get_assignment(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssignmentResponse:
    assignment = AssignmentRepository(db).get_by_id(assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")
    verify_patient_access(db, assignment.patient_id, current_user)
    return _serialize_assignment(assignment, db)


@router.put("/{assignment_id}", response_model=AssignmentResponse)
def update_assignment(
    assignment_id: uuid.UUID,
    payload: AssignmentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssignmentResponse:
    repo = AssignmentRepository(db)
    assignment = repo.get_by_id(assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")
    verify_patient_access(db, assignment.patient_id, current_user)

    if current_user.role == "patient":
        if payload.due_date is not None or payload.repetitions is not None or payload.status == "ARCHIVED":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Patients can only update practice repetition progress.",
            )

    if payload.repetitions is not None:
        assignment.repetitions = payload.repetitions
    if payload.due_date is not None:
        cmp_due = payload.due_date if payload.due_date.tzinfo else payload.due_date.replace(tzinfo=timezone.utc)
        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        if cmp_due < today_start:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Due date must be today or later.",
            )
        assignment.due_date = payload.due_date

    if payload.increment_repetition:
        assignment.completed_repetitions = min(
            assignment.repetitions, assignment.completed_repetitions + 1
        )
    elif payload.completed_repetitions is not None:
        assignment.completed_repetitions = min(
            assignment.repetitions, payload.completed_repetitions
        )

    if payload.status is not None:
        assignment.status = payload.status
    elif payload.increment_repetition or payload.completed_repetitions is not None:
        if assignment.completed_repetitions >= assignment.repetitions:
            assignment.status = "COMPLETED"
        elif assignment.completed_repetitions > 0:
            assignment.status = "IN_PROGRESS"

    updated = repo.update(assignment)
    return _serialize_assignment(updated, db)
