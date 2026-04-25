from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.models.conversation import Conversation
from app.models.message import Message
from app.schemas.conversation_schema import ConversationCreate


class ConversationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, payload: ConversationCreate) -> Conversation:
        conversation = Conversation(**payload.model_dump())
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation

    def get_by_id(self, conversation_id: UUID) -> Conversation | None:
        return (
            self.db.query(Conversation)
            .options(joinedload(Conversation.messages))
            .filter(Conversation.id == conversation_id)
            .first()
        )

    def list_by_student(self, student_id: UUID) -> list[Conversation]:
        return (
            self.db.query(Conversation)
            .options(joinedload(Conversation.messages))
            .filter(Conversation.student_id == student_id)
            .order_by(Conversation.created_at.desc())
            .all()
        )

    def add_message(self, conversation_id: UUID, role: str, content: str) -> Message:
        message = Message(conversation_id=conversation_id, role=role, content=content)
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def list_messages(self, conversation_id: UUID) -> list[Message]:
        return (
            self.db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
            .all()
        )
