"""Target repository."""
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Patient, Target, User


class TargetRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_user(
        self,
        user: User,
        *,
        patient_id: uuid.UUID | None = None,
        target_type: str | None = None,
        difficulty: str | None = None,
        search: str | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[Target], int]:
        stmt = select(Target).join(Patient, Target.patient_id == Patient.id).where(
            Patient.is_archived.is_(False)
        )
        if user.role == "therapist":
            stmt = stmt.where(Patient.therapist_id == user.id)
        elif user.role == "patient":
            stmt = stmt.where(Patient.user_id == user.id)

        if patient_id is not None:
            stmt = stmt.where(Target.patient_id == patient_id)
        if target_type:
            stmt = stmt.where(Target.target_type == target_type)
        if difficulty:
            stmt = stmt.where(func.lower(Target.difficulty) == difficulty.strip().lower())
        if search:
            like = f"%{search.strip()}%"
            stmt = stmt.where(
                Target.target_value.ilike(like)
                | Target.description.ilike(like)
                | Target.context.ilike(like)
            )

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(Target.created_at.desc()).offset(skip).limit(limit)
            ).all()
        )
        return items, total

    def get_by_id(self, target_id: uuid.UUID) -> Target | None:
        return self.db.get(Target, target_id)

    def create(self, target: Target) -> Target:
        self.db.add(target)
        self.db.commit()
        self.db.refresh(target)
        return target

    def update(self, target: Target) -> Target:
        self.db.add(target)
        self.db.commit()
        self.db.refresh(target)
        return target

    def delete(self, target: Target) -> None:
        self.db.delete(target)
        self.db.commit()
