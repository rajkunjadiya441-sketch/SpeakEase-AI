"""Patient repository with therapist ownership scoping."""
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Assignment, Patient, Target, User


class PatientRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_user(
        self,
        user: User,
        *,
        status: str | None = None,
        search: str | None = None,
        include_archived: bool = False,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[Patient], int]:
        stmt = select(Patient)
        if user.role == "therapist":
            stmt = stmt.where(Patient.therapist_id == user.id)
        elif user.role == "patient":
            stmt = stmt.where(Patient.user_id == user.id)

        if not include_archived:
            stmt = stmt.where(Patient.is_archived.is_(False))
        if status:
            stmt = stmt.where(Patient.status == status)
        if search:
            like = f"%{search.strip()}%"
            stmt = stmt.where(Patient.name.ilike(like) | Patient.email.ilike(like))

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(Patient.created_at.desc()).offset(skip).limit(limit)
            ).all()
        )
        return items, total

    def get_counts(self, patient_ids: list[uuid.UUID]) -> dict[uuid.UUID, tuple[int, int]]:
        if not patient_ids:
            return {}
        target_rows = self.db.execute(
            select(Target.patient_id, func.count(Target.id))
            .where(Target.patient_id.in_(patient_ids))
            .group_by(Target.patient_id)
        ).all()
        target_counts = {pid: count for pid, count in target_rows}

        assignment_rows = self.db.execute(
            select(Assignment.patient_id, func.count(Assignment.id))
            .where(
                Assignment.patient_id.in_(patient_ids),
                Assignment.status.notin_(["COMPLETED", "ARCHIVED"]),
            )
            .group_by(Assignment.patient_id)
        ).all()
        assignment_counts = {pid: count for pid, count in assignment_rows}

        return {
            pid: (target_counts.get(pid, 0), assignment_counts.get(pid, 0))
            for pid in patient_ids
        }

    def get_by_id(self, patient_id: uuid.UUID) -> Patient | None:
        return self.db.get(Patient, patient_id)

    def get_by_therapist_and_email(self, therapist_id: uuid.UUID, email: str) -> Patient | None:
        stmt = select(Patient).where(
            Patient.therapist_id == therapist_id,
            func.lower(Patient.email) == email.lower().strip(),
        )
        return self.db.scalar(stmt)

    def create(self, patient: Patient) -> Patient:
        self.db.add(patient)
        self.db.commit()
        self.db.refresh(patient)
        return patient

    def update(self, patient: Patient) -> Patient:
        self.db.add(patient)
        self.db.commit()
        self.db.refresh(patient)
        return patient
