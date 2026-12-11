"""Speech target model belonging to a patient."""
import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONType, TimestampMixin, UUIDType, new_uuid


class Target(TimestampMixin, Base):
    __tablename__ = "targets"
    __table_args__ = (
        CheckConstraint(
            "target_type IN ('SOUND', 'SYLLABLE', 'WORD', 'PHRASE', 'SENTENCE', 'EVERYDAY USE')",
            name="ck_targets_type",
        ),
        CheckConstraint(
            "difficulty IN ('Beginner', 'Intermediate', 'Advanced', 'BEGINNER', 'INTERMEDIATE', 'ADVANCED')",
            name="ck_targets_difficulty",
        ),
        Index("ix_targets_patient_type", "patient_id", "target_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=new_uuid)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)
    target_value: Mapped[str] = mapped_column(String(500), nullable=False)
    language: Mapped[str] = mapped_column(String(100), nullable=False, default="English (US)")
    difficulty: Mapped[str] = mapped_column(String(50), nullable=False, default="Beginner")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    examples: Mapped[list] = mapped_column(JSONType, nullable=False, default=list)
    related_phrases: Mapped[str] = mapped_column(Text, nullable=False, default="")
    context: Mapped[str] = mapped_column(Text, nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")

    patient: Mapped["Patient"] = relationship(back_populates="targets")
    exercises: Mapped[list["Exercise"]] = relationship(back_populates="target")
