from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth_dependencies import ensure_student_access, get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.proposal_repository import ProposalRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.survey_repository import SurveyRepository
from app.schemas.proposal_schema import (
    ResearchProposalFinalizeRequest,
    ResearchProposalResponse,
)
from app.services.llm_service import LLMService
from app.services.proposal_service import ProposalService
from app.services.survey_context_service import SurveyContextService


router = APIRouter(prefix="/proposals", tags=["proposals"])


def get_proposal_service(db: Session) -> ProposalService:
    return ProposalService(
        student_repository=StudentRepository(db),
        survey_repository=SurveyRepository(db),
        conversation_repository=ConversationRepository(db),
        proposal_repository=ProposalRepository(db),
        llm_service=LLMService(),
        survey_context_service=SurveyContextService(),
    )


def _finalize_proposal(
    payload: ResearchProposalFinalizeRequest,
    db: Session,
) -> ResearchProposalResponse:
    service = get_proposal_service(db)
    proposal = service.generate(
        student_id=payload.student_id,
        conversation_id=payload.conversation_id,
    )
    return ResearchProposalResponse.model_validate(proposal)


@router.post("/finalize", response_model=ResearchProposalResponse)
def finalize_proposal(
    payload: ResearchProposalFinalizeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ResearchProposalResponse:
    ensure_student_access(current_user, payload.student_id)
    return _finalize_proposal(payload, db)


@router.post("/generate", response_model=ResearchProposalResponse)
def generate_proposal(
    payload: ResearchProposalFinalizeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ResearchProposalResponse:
    ensure_student_access(current_user, payload.student_id)
    return _finalize_proposal(payload, db)


@router.get("/{proposal_id}", response_model=ResearchProposalResponse)
def get_proposal(
    proposal_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ResearchProposalResponse:
    repository = ProposalRepository(db)
    proposal = repository.get_by_id(proposal_id)
    if proposal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found.",
        )
    ensure_student_access(current_user, proposal.student_id)
    return ResearchProposalResponse.model_validate(proposal)


@router.get("/student/{student_id}", response_model=list[ResearchProposalResponse])
def list_proposals(
    student_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ResearchProposalResponse]:
    ensure_student_access(current_user, student_id)
    repository = ProposalRepository(db)
    proposals = repository.list_by_student(student_id)
    return [ResearchProposalResponse.model_validate(proposal) for proposal in proposals]
