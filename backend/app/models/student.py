from __future__ import annotations

import uuid

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class Student(TimestampMixin, Base):
    __tablename__ = "students"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    grade: Mapped[str | None] = mapped_column(String(50), nullable=True)
    section: Mapped[str | None] = mapped_column(String(50), nullable=True)

    user_account = relationship("User", back_populates="student", uselist=False)
    surveys = relationship("StudentSurvey", back_populates="student", cascade="all, delete-orphan")
    conversations = relationship(
        "Conversation",
        back_populates="student",
        cascade="all, delete-orphan",
    )
    research_proposals = relationship(
        "ResearchProposal",
        back_populates="student",
        cascade="all, delete-orphan",
    )
