from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class StudentCreate(BaseModel):
    name: str
    grade: str | None = None
    section: str | None = None


class StudentResponse(BaseModel):
    id: UUID
    name: str
    grade: str | None = None
    section: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


StudentRead = StudentResponse
