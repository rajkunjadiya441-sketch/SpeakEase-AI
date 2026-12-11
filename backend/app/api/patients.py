"""Patient CRUD API endpoints with therapist ownership validation."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Patient, User
from app.repositories import PatientRepository
from app.schemas import PatientCreate, PatientListResponse, PatientResponse, PatientUpdate
from app.security import get_current_user, require_therapist, verify_patient_access

router = APIRouter(prefix="/patients", tags=["patients"])


def _to_patient_response(patient: Patient, counts: tuple[int, int] = (0, 0)) -> PatientResponse:
    base = PatientResponse.model_validate(patient)
    base.assigned_targets_count = counts[0]
    base.active_exercises_count = counts[1]
    return base


@router.post("", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
def create_patient(
    payload: PatientCreate,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> PatientResponse:
    repo = PatientRepository(db)
    existing = repo.get_by_therapist_and_email(current_user.id, payload.email)
    if existing is not None:
        if existing.is_archived:
            existing.is_archived = False
            existing.name = payload.name.strip()
            existing.phone = payload.phone.strip()
            existing.status = payload.status
            existing.notes = payload.notes.strip()
            restored = repo.update(existing)
            counts = repo.get_counts([restored.id]).get(restored.id, (0, 0))
            return _to_patient_response(restored, counts)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A patient with this email is already enrolled under your care.",
        )

    patient = Patient(
        therapist_id=current_user.id,
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        phone=payload.phone.strip(),
        status=payload.status,
        notes=payload.notes.strip(),
    )
    created = repo.create(patient)
    return _to_patient_response(created, (0, 0))


@router.get("", response_model=PatientListResponse)
def list_patients(
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    include_archived: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PatientListResponse:
    repo = PatientRepository(db)
    patients, total = repo.list_for_user(
        current_user,
        status=status_filter,
        search=search,
        include_archived=include_archived,
        skip=skip,
        limit=limit,
    )
    counts_map = repo.get_counts([p.id for p in patients])
    items = [_to_patient_response(p, counts_map.get(p.id, (0, 0))) for p in patients]
    return PatientListResponse(items=items, total=total, skip=skip, limit=limit)


@router.get("/{patient_id}", response_model=PatientResponse)
def get_patient(
    patient_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PatientResponse:
    patient = verify_patient_access(db, patient_id, current_user)
    counts = PatientRepository(db).get_counts([patient.id]).get(patient.id, (0, 0))
    return _to_patient_response(patient, counts)


@router.put("/{patient_id}", response_model=PatientResponse)
def update_patient(
    patient_id: uuid.UUID,
    payload: PatientUpdate,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> PatientResponse:
    patient = verify_patient_access(db, patient_id, current_user)
    repo = PatientRepository(db)

    if payload.email is not None:
        normalized_email = payload.email.lower().strip()
        existing = repo.get_by_therapist_and_email(patient.therapist_id, normalized_email)
        if existing is not None and existing.id != patient.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another patient with this email already exists.",
            )
        patient.email = normalized_email

    if payload.name is not None:
        patient.name = payload.name.strip()
    if payload.phone is not None:
        patient.phone = payload.phone.strip()
    if payload.status is not None:
        patient.status = payload.status
        patient.is_archived = payload.status == "Archived"
    if payload.notes is not None:
        patient.notes = payload.notes.strip()

    updated = repo.update(patient)
    counts = repo.get_counts([updated.id]).get(updated.id, (0, 0))
    return _to_patient_response(updated, counts)


@router.delete("/{patient_id}")
def archive_patient(
    patient_id: uuid.UUID,
    current_user: User = Depends(require_therapist),
    db: Session = Depends(get_db),
) -> dict:
    patient = verify_patient_access(db, patient_id, current_user)
    patient.is_archived = True
    patient.status = "Archived"
    PatientRepository(db).update(patient)
    return {"success": True, "id": str(patient.id), "archived": True}
