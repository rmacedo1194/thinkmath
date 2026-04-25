from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth_dependencies import ensure_student_access, get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.conversation_schema import (
    ConversationCreate,
    ConversationResponse,
    ConversationStartRequest,
)


router = APIRouter(prefix="/conversations", tags=["conversations"])


def _create_conversation(
    payload: ConversationStartRequest,
    db: Session,
    current_user: User,
) -> ConversationResponse:
    ensure_student_access(current_user, payload.student_id)
    student_repository = StudentRepository(db)
    if student_repository.get_by_id(payload.student_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )
    repository = ConversationRepository(db)
    conversation = repository.create(ConversationCreate(student_id=payload.student_id))
    return ConversationResponse.model_validate(conversation)


@router.post("/start", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def start_conversation(
    payload: ConversationStartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationResponse:
    return _create_conversation(payload, db, current_user)


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationStartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationResponse:
    return _create_conversation(payload, db, current_user)


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(
    conversation_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConversationResponse:
    repository = ConversationRepository(db)
    conversation = repository.get_by_id(conversation_id)
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )
    ensure_student_access(current_user, conversation.student_id)
    return ConversationResponse.model_validate(conversation)


@router.get("/student/{student_id}", response_model=list[ConversationResponse])
def list_conversations(
    student_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ConversationResponse]:
    ensure_student_access(current_user, student_id)
    repository = ConversationRepository(db)
    conversations = repository.list_by_student(student_id)
    return [ConversationResponse.model_validate(conversation) for conversation in conversations]
