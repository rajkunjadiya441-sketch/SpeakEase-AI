"""Daily practice set and item repository."""
from datetime import date
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import DailyPracticeItem, DailyPracticeSet, Exercise, Patient, User


class PracticeRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_user(
        self,
        user: User,
        *,
        patient_id: uuid.UUID | None = None,
        practice_date: date | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[DailyPracticeSet], int]:
        stmt = (
            select(DailyPracticeSet)
            .join(Patient, DailyPracticeSet.patient_id == Patient.id)
            .options(
                joinedload(DailyPracticeSet.items)
                .joinedload(DailyPracticeItem.exercise)
                .joinedload(Exercise.target)
            )
            .where(Patient.is_archived.is_(False))
        )
        if user.role == "therapist":
            stmt = stmt.where(Patient.therapist_id == user.id)
        elif user.role == "patient":
            stmt = stmt.where(Patient.user_id == user.id)

        if patient_id is not None:
            stmt = stmt.where(DailyPracticeSet.patient_id == patient_id)
        if practice_date is not None:
            stmt = stmt.where(DailyPracticeSet.practice_date == practice_date)

        count_stmt = select(func.count()).select_from(
            stmt.with_only_columns(DailyPracticeSet.id).subquery()
        )
        total = self.db.scalar(count_stmt) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(DailyPracticeSet.practice_date.desc()).offset(skip).limit(limit)
            ).unique().all()
        )
        return items, total

    def get_by_id(self, practice_set_id: uuid.UUID) -> DailyPracticeSet | None:
        stmt = (
            select(DailyPracticeSet)
            .options(
                joinedload(DailyPracticeSet.items)
                .joinedload(DailyPracticeItem.exercise)
                .joinedload(Exercise.target)
            )
            .where(DailyPracticeSet.id == practice_set_id)
        )
        return self.db.scalar(stmt)

    def get_by_patient_and_date(
        self, patient_id: uuid.UUID, practice_date: date
    ) -> DailyPracticeSet | None:
        stmt = select(DailyPracticeSet).where(
            DailyPracticeSet.patient_id == patient_id,
            DailyPracticeSet.practice_date == practice_date,
        )
        return self.db.scalar(stmt)

    def save(self, practice_set: DailyPracticeSet) -> DailyPracticeSet:
        self.db.add(practice_set)
        self.db.commit()
        return self.get_by_id(practice_set.id) or practice_set
