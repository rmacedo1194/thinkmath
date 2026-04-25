from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class StudentSurveyCreate(BaseModel):
    student_id: UUID
    favorite_subjects: list[str]
    interests: list[str]
    skills: list[str]
    preferred_project_type: str
    preferred_methodology: str
    available_time: str
    difficulty_preference: str
    additional_notes: str | None = None


class StudentSurveyResponse(BaseModel):
    id: UUID
    student_id: UUID
    favorite_subjects: list[str] | None = None
    interests: list[str] | None = None
    skills: list[str] | None = None
    preferred_project_type: str | None = None
    preferred_methodology: str | None = None
    available_time: str | None = None
    difficulty_preference: str | None = None
    additional_notes: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


SurveyCreate = StudentSurveyCreate
SurveyRead = StudentSurveyResponse
