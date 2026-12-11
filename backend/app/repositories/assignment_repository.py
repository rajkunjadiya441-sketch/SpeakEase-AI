"""Assignment repository."""
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Assignment, Exercise, Patient, User


class AssignmentRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_user(
        self,
        user: User,
        *,
        patient_id: uuid.UUID | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[Assignment], int]:
        stmt = (
            select(Assignment)
            .join(Patient, Assignment.patient_id == Patient.id)
            .options(joinedload(Assignment.exercise).joinedload(Exercise.target))
            .where(Patient.is_archived.is_(False))
        )
        if user.role == "therapist":
            stmt = stmt.where(Patient.therapist_id == user.id)
        elif user.role == "patient":
            stmt = stmt.where(Patient.user_id == user.id)

        if patient_id is not None:
            stmt = stmt.where(Assignment.patient_id == patient_id)
        if status:
            stmt = stmt.where(Assignment.status == status)

        count_stmt = select(func.count()).select_from(
            stmt.with_only_columns(Assignment.id).subquery()
        )
        total = self.db.scalar(count_stmt) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(Assignment.assigned_at.desc()).offset(skip).limit(limit)
            ).unique().all()
        )
        return items, total

    def get_by_id(self, assignment_id: uuid.UUID) -> Assignment | None:
        stmt = (
            select(Assignment)
            .options(joinedload(Assignment.exercise).joinedload(Exercise.target))
            .where(Assignment.id == assignment_id)
        )
        return self.db.scalar(stmt)

    def create_with_exercise_update(self, assignment: Assignment, exercise: Exercise) -> Assignment:
        if exercise.status == "APPROVED":
            exercise.status = "ASSIGNED"
            self.db.add(exercise)
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)
        return self.get_by_id(assignment.id) or assignment

    def update(self, assignment: Assignment) -> Assignment:
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)
        return self.get_by_id(assignment.id) or assignment
