from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.survey import Survey
from app.schemas.survey_schema import SurveyCreate


class SurveyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, payload: SurveyCreate) -> Survey:
        survey = Survey(**payload.model_dump())
        self.db.add(survey)
        self.db.commit()
        self.db.refresh(survey)
        return survey

    def get_by_id(self, survey_id: UUID) -> Survey | None:
        return self.db.get(Survey, survey_id)

    def get_latest_by_student(self, student_id: UUID) -> Survey | None:
        return (
            self.db.query(Survey)
            .filter(Survey.student_id == student_id)
            .order_by(Survey.created_at.desc())
            .first()
        )

    def list_by_student(self, student_id: UUID) -> list[Survey]:
        return (
            self.db.query(Survey)
            .filter(Survey.student_id == student_id)
            .order_by(Survey.created_at.desc())
            .all()
        )
