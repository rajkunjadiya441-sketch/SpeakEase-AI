"""Patient model owned by a therapist."""
from datetime import datetime
import uuid

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDType, new_uuid


class Patient(TimestampMixin, Base):
    __tablename__ = "patients"
    __table_args__ = (
        UniqueConstraint("therapist_id", "email", name="uq_patients_therapist_email"),
        CheckConstraint(
            "status IN ('Active', 'Needs Attention', 'New', 'Inactive', 'Archived')",
            name="ck_patients_status",
        ),
        Index("ix_patients_therapist_status", "therapist_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=new_uuid)
    therapist_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="Active")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    last_practice_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    therapist: Mapped["User"] = relationship(
        back_populates="patients", foreign_keys=[therapist_id]
    )
    user_account: Mapped["User | None"] = relationship(
        back_populates="patient_profile", foreign_keys=[user_id]
    )
    targets: Mapped[list["Target"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan"
    )
    assignments: Mapped[list["Assignment"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan"
    )
    daily_practice_sets: Mapped[list["DailyPracticeSet"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan"
    )
