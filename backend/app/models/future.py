"""Future-compatible schema foundations for held-back modules.

Excluded from the current milestone:
- Speech attempt persistence and cloud recording storage
- GOP / phoneme assessment results and personalized recommendations
"""
from datetime import date, datetime
import uuid

from sqlalchemy import CheckConstraint, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, JSONType, TimestampMixin, UUIDType, new_uuid, utcnow


class Attempt(TimestampMixin, Base):
    __tablename__ = "attempts"
    __table_args__ = (
        CheckConstraint("review_status IN ('PENDING', 'REVIEWED')", name="ck_attempts_review_status"),
        Index("ix_attempts_patient_submitted", "patient_id", "submitted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=new_uuid)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    exercise_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDType, ForeignKey("exercises.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDType, ForeignKey("targets.id", ondelete="SET NULL"), nullable=True
    )
    assignment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDType, ForeignKey("assignments.id", ondelete="SET NULL"), nullable=True
    )
    audio_storage_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    audio_mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    recording_duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    expected_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    transcript: Mapped[str] = mapped_column(Text, nullable=False, default="")
    aligned_words: Mapped[list] = mapped_column(JSONType, nullable=False, default=list)
    alignment_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    therapist_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    review_status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING")
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AssessmentResult(TimestampMixin, Base):
    __tablename__ = "assessment_results"

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=new_uuid)
    attempt_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, ForeignKey("attempts.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    model_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    phoneme_scores: Mapped[list] = mapped_column(JSONType, nullable=False, default=list)
    feedback_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_metrics: Mapped[dict] = mapped_column(JSONType, nullable=False, default=dict)


class Progress(TimestampMixin, Base):
    __tablename__ = "progress"
    __table_args__ = (
        Index("ix_progress_patient_period", "patient_id", "period_start", "period_end"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=new_uuid)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDType, ForeignKey("targets.id", ondelete="SET NULL"), nullable=True
    )
    period_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    period_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    total_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_assignments: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary_metrics: Mapped[dict] = mapped_column(JSONType, nullable=False, default=dict)


class Recommendation(TimestampMixin, Base):
    __tablename__ = "recommendations"
    __table_args__ = (
        CheckConstraint("status IN ('PENDING', 'ACCEPTED', 'DISMISSED')", name="ck_recommendations_status"),
        Index("ix_recommendations_patient_status", "patient_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=new_uuid)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDType, ForeignKey("targets.id", ondelete="SET NULL"), nullable=True
    )
    exercise_id: Mapped[uuid.UUID | None] = mapped_column(
        UUIDType, ForeignKey("exercises.id", ondelete="SET NULL"), nullable=True
    )
    recommendation_type: Mapped[str] = mapped_column(String(100), nullable=False, default="FUTURE")
    rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING")
