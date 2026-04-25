from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.message_schema import MessageResponse


class ConversationCreate(BaseModel):
    student_id: UUID
    status: str = "active"
    current_stage: str = "initial_suggestion"


class ConversationStartRequest(BaseModel):
    student_id: UUID


class ConversationResponse(BaseModel):
    id: UUID
    student_id: UUID
    status: str
    current_stage: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


ConversationRead = ConversationResponse
