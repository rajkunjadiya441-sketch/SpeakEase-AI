"""Exercise repository with filtering, ownership scoping, and duplicate checks."""
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import Assignment, DailyPracticeItem, Exercise, Patient, Target, User


class ExerciseRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_user(
        self,
        user: User,
        *,
        target_sound: str | None = None,
        target_id: uuid.UUID | None = None,
        patient_id: uuid.UUID | None = None,
        exercise_type: str | None = None,
        difficulty: str | None = None,
        level: str | None = None,
        status: str | None = None,
        is_library: bool | None = None,
        include_archived: bool = False,
        search: str | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[Exercise], int]:
        stmt = select(Exercise).options(joinedload(Exercise.target))

        if user.role == "therapist":
            owned_patient_targets = (
                select(Target.id)
                .join(Patient, Target.patient_id == Patient.id)
                .where(Patient.therapist_id == user.id)
            )
            stmt = stmt.where(
                or_(
                    Exercise.is_library.is_(True),
                    Exercise.created_by_user_id == user.id,
                    Exercise.target_id.in_(owned_patient_targets),
                )
            )
        elif user.role == "patient":
            patient_ids = select(Patient.id).where(Patient.user_id == user.id)
            assigned_ex_ids = select(Assignment.exercise_id).where(
                Assignment.patient_id.in_(patient_ids)
            )
            stmt = stmt.where(
                Exercise.id.in_(assigned_ex_ids),
                Exercise.status.in_(["APPROVED", "ASSIGNED"]),
            )

        if not include_archived and status != "ARCHIVED":
            stmt = stmt.where(Exercise.status != "ARCHIVED")
        if target_sound:
            stmt = stmt.where(Exercise.target_sound == target_sound)
        if target_id is not None:
            stmt = stmt.where(Exercise.target_id == target_id)
        if patient_id is not None:
            patient_target_ids = select(Target.id).where(Target.patient_id == patient_id)
            if is_library is False:
                stmt = stmt.where(Exercise.target_id.in_(patient_target_ids))
            else:
                stmt = stmt.where(
                    or_(
                        Exercise.target_id.in_(patient_target_ids),
                        Exercise.is_library.is_(True),
                    )
                )
        if exercise_type:
            stmt = stmt.where(Exercise.exercise_type == exercise_type)
        if difficulty:
            stmt = stmt.where(Exercise.difficulty == difficulty)
        if level:
            stmt = stmt.where(Exercise.level == level)
        if status:
            stmt = stmt.where(Exercise.status == status)
        if is_library is not None:
            stmt = stmt.where(Exercise.is_library.is_(is_library))
        if search:
            like = f"%{search.strip()}%"
            stmt = stmt.where(Exercise.title.ilike(like) | Exercise.instructions.ilike(like))

        count_stmt = select(func.count()).select_from(stmt.with_only_columns(Exercise.id).subquery())
        total = self.db.scalar(count_stmt) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(Exercise.created_at.desc()).offset(skip).limit(limit)
            ).unique().all()
        )
        return items, total

    def get_by_id(self, exercise_id: uuid.UUID) -> Exercise | None:
        stmt = (
            select(Exercise)
            .options(joinedload(Exercise.target))
            .where(Exercise.id == exercise_id)
        )
        return self.db.scalar(stmt)

    def find_duplicate(self, title: str, target_sound: str | None, target_id: uuid.UUID | None) -> Exercise | None:
        stmt = select(Exercise).where(
            func.lower(Exercise.title) == title.strip().lower(),
            Exercise.status != "ARCHIVED",
        )
        if target_sound:
            stmt = stmt.where(Exercise.target_sound == target_sound)
        if target_id is not None:
            stmt = stmt.where(Exercise.target_id == target_id)
        return self.db.scalar(stmt)

    def has_references(self, exercise_id: uuid.UUID) -> bool:
        has_assignment = self.db.scalar(
            select(Assignment.id).where(Assignment.exercise_id == exercise_id).limit(1)
        )
        if has_assignment is not None:
            return True
        has_daily = self.db.scalar(
            select(DailyPracticeItem.id).where(DailyPracticeItem.exercise_id == exercise_id).limit(1)
        )
        return has_daily is not None

    def create(self, exercise: Exercise) -> Exercise:
        self.db.add(exercise)
        self.db.commit()
        self.db.refresh(exercise)
        return self.get_by_id(exercise.id) or exercise

    def create_many(self, exercises: list[Exercise]) -> list[Exercise]:
        self.db.add_all(exercises)
        self.db.commit()
        return [self.get_by_id(ex.id) or ex for ex in exercises]

    def update(self, exercise: Exercise) -> Exercise:
        self.db.add(exercise)
        self.db.commit()
        self.db.refresh(exercise)
        return self.get_by_id(exercise.id) or exercise

    def delete(self, exercise: Exercise) -> None:
        self.db.delete(exercise)
        self.db.commit()
