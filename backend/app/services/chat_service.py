from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status

from app.prompts.chat_guidance_prompt import build_chat_guidance_prompt
from app.prompts.initial_suggestion_prompt import build_initial_suggestion_prompt
from app.prompts.system_prompt import get_system_prompt
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.survey_repository import SurveyRepository
from app.schemas.chat_schema import ChatResponse, InitialSuggestionRequest
from app.schemas.conversation_schema import ConversationCreate
from app.schemas.message_schema import MessageResponse
from app.services.llm_service import LLMService
from app.services.survey_context_service import SurveyContextService


class ChatService:
    def __init__(
        self,
        student_repository: StudentRepository,
        survey_repository: SurveyRepository,
        conversation_repository: ConversationRepository,
        llm_service: LLMService,
        survey_context_service: SurveyContextService,
    ) -> None:
        self.student_repository = student_repository
        self.survey_repository = survey_repository
        self.conversation_repository = conversation_repository
        self.llm_service = llm_service
        self.survey_context_service = survey_context_service

    def generate_initial_suggestions(self, payload: InitialSuggestionRequest) -> ChatResponse:
        student = self._get_student(payload.student_id)
        survey = self._get_survey_for_student(payload.student_id, payload.survey_id)
        survey_context = self.survey_context_service.build_context(student, survey)

        conversation = self.conversation_repository.create(
            ConversationCreate(
                student_id=student.id,
                status="active",
                current_stage="initial_suggestion",
            )
        )

        prompt = build_initial_suggestion_prompt(survey_context, payload.additional_context)
        reply = self.llm_service.generate_text(get_system_prompt(), prompt)
        assistant_message = self.conversation_repository.add_message(
            conversation_id=conversation.id,
            role="assistant",
            content=reply,
        )
        return ChatResponse(
            conversation_id=conversation.id,
            reply=reply,
            assistant_message=MessageResponse.model_validate(assistant_message),
        )

    def respond(self, student_id: UUID, conversation_id: UUID, user_message: str) -> ChatResponse:
        student = self._get_student(student_id)
        conversation = self.conversation_repository.get_by_id(conversation_id)
        if conversation is None or conversation.student_id != student.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found for this student.",
            )

        survey = self._get_survey_for_student(student.id, None)
        survey_context = self.survey_context_service.build_context(student, survey)

        self.conversation_repository.add_message(
            conversation_id=conversation.id,
            role="user",
            content=user_message,
        )
        history = self._format_conversation_history(conversation.id)

        prompt = build_chat_guidance_prompt(survey_context, history, user_message)
        reply = self.llm_service.generate_text(get_system_prompt(), prompt)
        assistant_message = self.conversation_repository.add_message(
            conversation_id=conversation.id,
            role="assistant",
            content=reply,
        )
        return ChatResponse(
            conversation_id=conversation.id,
            reply=reply,
            assistant_message=MessageResponse.model_validate(assistant_message),
        )

    def _get_student(self, student_id: UUID):
        student = self.student_repository.get_by_id(student_id)
        if student is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student not found.",
            )
        return student

    def _get_survey_for_student(self, student_id: UUID, survey_id: UUID | None):
        survey = (
            self.survey_repository.get_by_id(survey_id)
            if survey_id
            else self.survey_repository.get_latest_by_student(student_id)
        )
        if survey is None or survey.student_id != student_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Survey not found for this student.",
            )
        return survey

    def _format_conversation_history(self, conversation_id: UUID) -> str:
        messages = self.conversation_repository.list_messages(conversation_id)
        if not messages:
            return "No messages yet."
        return "\n".join(f"{message.role}: {message.content}" for message in messages)
