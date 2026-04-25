from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.research_proposal import ResearchProposal


class ProposalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, proposal_id: UUID) -> ResearchProposal | None:
        return self.db.get(ResearchProposal, proposal_id)

    def get_by_conversation(self, conversation_id: UUID) -> ResearchProposal | None:
        return (
            self.db.query(ResearchProposal)
            .filter(ResearchProposal.conversation_id == conversation_id)
            .first()
        )

    def list_by_student(self, student_id: UUID) -> list[ResearchProposal]:
        return (
            self.db.query(ResearchProposal)
            .filter(ResearchProposal.student_id == student_id)
            .order_by(ResearchProposal.created_at.desc())
            .all()
        )

    def upsert(self, student_id: UUID, conversation_id: UUID, payload: dict) -> ResearchProposal:
        proposal = self.get_by_conversation(conversation_id)
        if proposal is None:
            proposal = ResearchProposal(
                student_id=student_id,
                conversation_id=conversation_id,
                **payload,
            )
            self.db.add(proposal)
        else:
            for field, value in payload.items():
                setattr(proposal, field, value)
        self.db.commit()
        self.db.refresh(proposal)
        return proposal
