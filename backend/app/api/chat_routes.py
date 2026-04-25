from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.auth_dependencies import ensure_student_access, get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.survey_repository import SurveyRepository
from app.schemas.chat_schema import ChatRequest, ChatResponse, InitialSuggestionRequest
from app.services.chat_service import ChatService
from app.services.llm_service import LLMService
from app.services.survey_context_service import SurveyContextService


router = APIRouter(prefix="/chat", tags=["chat"])


def get_chat_service(db: Session) -> ChatService:
    return ChatService(
        student_repository=StudentRepository(db),
        survey_repository=SurveyRepository(db),
        conversation_repository=ConversationRepository(db),
        llm_service=LLMService(),
        survey_context_service=SurveyContextService(),
    )


@router.post("/suggestions", response_model=ChatResponse)
def get_initial_suggestions(
    payload: InitialSuggestionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    ensure_student_access(current_user, payload.student_id)
    service = get_chat_service(db)
    return service.generate_initial_suggestions(payload)


@router.post("/respond", response_model=ChatResponse)
def respond_in_chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    ensure_student_access(current_user, payload.student_id)
    service = get_chat_service(db)
    return service.respond(
        student_id=payload.student_id,
        conversation_id=payload.conversation_id,
        user_message=payload.message,
    )


@router.post("", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    ensure_student_access(current_user, payload.student_id)
    service = get_chat_service(db)
    return service.respond(
        student_id=payload.student_id,
        conversation_id=payload.conversation_id,
        user_message=payload.message,
    )
