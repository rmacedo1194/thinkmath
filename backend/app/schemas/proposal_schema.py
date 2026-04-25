from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ResearchProposalFinalizeRequest(BaseModel):
    student_id: UUID
    conversation_id: UUID


class ResearchProposalBase(BaseModel):
    title: str
    problem_statement: str
    research_question: str
    general_objective: str
    specific_objectives: list[str] | None = None
    methodology: str
    expected_result: str


class ResearchProposalResponse(ResearchProposalBase):
    id: UUID
    student_id: UUID
    conversation_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProposalLLMOutput(ResearchProposalBase):
    pass


ProposalGenerateRequest = ResearchProposalFinalizeRequest
ResearchProposalRead = ResearchProposalResponse
