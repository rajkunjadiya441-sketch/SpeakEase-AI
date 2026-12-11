"""Daily practice sets and items models."""
from datetime import date
import uuid

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDType, new_uuid


class DailyPracticeSet(TimestampMixin, Base):
    __tablename__ = "daily_practice_sets"
    __table_args__ = (
        UniqueConstraint("patient_id", "practice_date", name="uq_daily_practice_sets_patient_date"),
        CheckConstraint("status IN ('ACTIVE', 'COMPLETED', 'ARCHIVED')", name="ck_daily_practice_sets_status"),
        Index("ix_daily_practice_sets_patient_date", "patient_id", "practice_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=new_uuid)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    practice_date: Mapped[date] = mapped_column(Date, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False, default="Daily Practice Set")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="ACTIVE")
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    patient: Mapped["Patient"] = relationship(back_populates="daily_practice_sets")
    items: Mapped[list["DailyPracticeItem"]] = relationship(
        back_populates="practice_set",
        cascade="all, delete-orphan",
        order_by="DailyPracticeItem.order_index",
    )


class DailyPracticeItem(TimestampMixin, Base):
    __tablename__ = "daily_practice_items"
    __table_args__ = (
        CheckConstraint("target_repetitions >= 1 AND target_repetitions <= 50", name="ck_daily_items_reps"),
        CheckConstraint("completed_repetitions >= 0", name="ck_daily_items_completed"),
        CheckConstraint("status IN ('PENDING', 'IN_PROGRESS', 'COMPLETED')", name="ck_daily_items_status"),
        Index("ix_daily_practice_items_set_order", "practice_set_id", "order_index"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=new_uuid)
    practice_set_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, ForeignKey("daily_practice_sets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    exercise_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, ForeignKey("exercises.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    assignment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDType, ForeignKey("assignments.id", ondelete="SET NULL"), nullable=True
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    target_repetitions: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    completed_repetitions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING")

    practice_set: Mapped["DailyPracticeSet"] = relationship(back_populates="items")
    exercise: Mapped["Exercise"] = relationship()
    assignment: Mapped["Assignment | None"] = relationship()
