"""Target CRUD API endpoints with patient ownership validation."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Target, User
from app.repositories import TargetRepository
from app.schemas import TargetCreate, TargetListResponse, TargetResponse, TargetUpdate
from app.security import get_current_user, require_therapist, verify_patient_access

router = APIRouter(prefix="/targets", tags=["targets"])


@router.post("", response_model=TargetResponse, status_code=status.HTTP_201_CREATED)
def create_target(
    payload: TargetCreate,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> TargetResponse:
    verify_patient_access(db, payload.patient_id, current_user)
    target = Target(
        patient_id=payload.patient_id,
        target_type=payload.target_type,
        target_value=payload.target_value,
        language=payload.language.strip(),
        difficulty=payload.difficulty,
        description=payload.description.strip(),
        examples=payload.examples,
        related_phrases=payload.related_phrases.strip(),
        context=payload.context.strip(),
        notes=payload.notes.strip(),
    )
    created = TargetRepository(db).create(target)
    return TargetResponse.model_validate(created)


@router.get("", response_model=TargetListResponse)
def list_targets(
    patient_id: uuid.UUID | None = Query(default=None),
    target_type: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    search: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TargetListResponse:
    if patient_id is not None:
        verify_patient_access(db, patient_id, current_user)
    targets, total = TargetRepository(db).list_for_user(
        current_user,
        patient_id=patient_id,
        target_type=target_type,
        difficulty=difficulty,
        search=search,
        skip=skip,
        limit=limit,
    )
    return TargetListResponse(
        items=[TargetResponse.model_validate(t) for t in targets],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{target_id}", response_model=TargetResponse)
def get_target(
    target_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TargetResponse:
    target = TargetRepository(db).get_by_id(target_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target not found.")
    verify_patient_access(db, target.patient_id, current_user)
    return TargetResponse.model_validate(target)


@router.put("/{target_id}", response_model=TargetResponse)
def update_target(
    target_id: uuid.UUID,
    payload: TargetUpdate,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> TargetResponse:
    repo = TargetRepository(db)
    target = repo.get_by_id(target_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target not found.")
    verify_patient_access(db, target.patient_id, current_user)

    if payload.target_type is not None:
        target.target_type = payload.target_type
    if payload.target_value is not None:
        target.target_value = payload.target_value.strip()
    if payload.language is not None:
        target.language = payload.language.strip()
    if payload.difficulty is not None:
        target.difficulty = payload.difficulty
    if payload.description is not None:
        target.description = payload.description.strip()
    if payload.examples is not None:
        target.examples = payload.examples
    if payload.related_phrases is not None:
        target.related_phrases = payload.related_phrases.strip()
    if payload.context is not None:
        target.context = payload.context.strip()
    if payload.notes is not None:
        target.notes = payload.notes.strip()

    updated = repo.update(target)
    return TargetResponse.model_validate(updated)


@router.delete("/{target_id}")
def delete_target(
    target_id: uuid.UUID,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> dict:
    repo = TargetRepository(db)
    target = repo.get_by_id(target_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target not found.")
    verify_patient_access(db, target.patient_id, current_user)
    repo.delete(target)
    return {"success": True, "id": str(target_id)}
