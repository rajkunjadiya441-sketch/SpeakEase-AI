"""User account model for therapists, patients, and admins."""
import uuid

from sqlalchemy import CheckConstraint, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONType, TimestampMixin, UUIDType, new_uuid


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('therapist', 'patient', 'admin')", name="ck_users_role"),
        Index("ix_users_role", "role"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType, primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="therapist")
    preferences: Mapped[dict] = mapped_column(JSONType, nullable=False, default=dict)

    patients: Mapped[list["Patient"]] = relationship(
        back_populates="therapist",
        foreign_keys="Patient.therapist_id",
        cascade="all, delete-orphan",
    )
    patient_profile: Mapped["Patient | None"] = relationship(
        back_populates="user_account",
        foreign_keys="Patient.user_id",
        uselist=False,
    )
