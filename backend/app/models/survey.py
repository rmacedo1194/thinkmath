from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class StudentSurvey(TimestampMixin, Base):
    __tablename__ = "student_surveys"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    favorite_subjects: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    interests: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    skills: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    preferred_project_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    preferred_methodology: Mapped[str | None] = mapped_column(String(100), nullable=True)
    available_time: Mapped[str | None] = mapped_column(String(100), nullable=True)
    difficulty_preference: Mapped[str | None] = mapped_column(String(50), nullable=True)
    additional_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    student = relationship("Student", back_populates="surveys")


# Backward-compatible alias for existing imports in services/repositories.
Survey = StudentSurvey
