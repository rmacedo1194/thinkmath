from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.message_schema import MessageResponse


class InitialSuggestionRequest(BaseModel):
    student_id: UUID
    survey_id: UUID | None = None
    additional_context: str | None = None


class ChatRequest(BaseModel):
    student_id: UUID
    conversation_id: UUID
    message: str


class ChatResponse(BaseModel):
    conversation_id: UUID
    reply: str
    assistant_message: MessageResponse

    model_config = ConfigDict(from_attributes=True)


ChatMessageRequest = ChatRequest
