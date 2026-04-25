from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status

from app.prompts.final_proposal_prompt import build_final_proposal_prompt
from app.prompts.system_prompt import get_system_prompt
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.proposal_repository import ProposalRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.survey_repository import SurveyRepository
from app.schemas.proposal_schema import ProposalLLMOutput
from app.services.llm_service import LLMService
from app.services.survey_context_service import SurveyContextService


class ProposalService:
    def __init__(
        self,
        student_repository: StudentRepository,
        survey_repository: SurveyRepository,
        conversation_repository: ConversationRepository,
        proposal_repository: ProposalRepository,
        llm_service: LLMService,
        survey_context_service: SurveyContextService,
    ) -> None:
        self.student_repository = student_repository
        self.survey_repository = survey_repository
        self.conversation_repository = conversation_repository
        self.proposal_repository = proposal_repository
        self.llm_service = llm_service
        self.survey_context_service = survey_context_service

    def generate(
        self,
        student_id: UUID,
        conversation_id: UUID,
        survey_id: UUID | None = None,
    ):
        student = self.student_repository.get_by_id(student_id)
        if student is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student not found.",
            )

        conversation = self.conversation_repository.get_by_id(conversation_id)
        if conversation is None or conversation.student_id != student.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found for this student.",
            )

        survey = (
            self.survey_repository.get_by_id(survey_id)
            if survey_id
            else self.survey_repository.get_latest_by_student(student.id)
        )
        if survey is None or survey.student_id != student.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Survey not found for this student.",
            )

        messages = self.conversation_repository.list_messages(conversation.id)
        if not messages:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Conversation has no messages to transform into a proposal.",
            )

        survey_context = self.survey_context_service.build_context(student, survey)
        conversation_history = "\n".join(
            f"{message.role}: {message.content}" for message in messages
        )
        prompt = build_final_proposal_prompt(survey_context, conversation_history)
        llm_payload = self.llm_service.generate_json(
            get_system_prompt(),
            prompt,
            schema_name="research_proposal",
            schema=ProposalLLMOutput.model_json_schema(),
        )
        proposal_data = ProposalLLMOutput.model_validate(llm_payload).model_dump()
        return self.proposal_repository.upsert(
            student_id=student.id,
            conversation_id=conversation.id,
            payload=proposal_data,
        )
