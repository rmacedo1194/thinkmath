from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth_dependencies import ensure_student_access, get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.repositories.student_repository import StudentRepository
from app.repositories.survey_repository import SurveyRepository
from app.schemas.survey_schema import StudentSurveyCreate, StudentSurveyResponse


router = APIRouter(prefix="/surveys", tags=["surveys"])


@router.post("", response_model=StudentSurveyResponse, status_code=status.HTTP_201_CREATED)
def create_survey(
    payload: StudentSurveyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StudentSurveyResponse:
    ensure_student_access(current_user, payload.student_id)
    student_repository = StudentRepository(db)
    if student_repository.get_by_id(payload.student_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )

    survey_repository = SurveyRepository(db)
    survey = survey_repository.create(payload)
    return StudentSurveyResponse.model_validate(survey)


@router.get("/{survey_id}", response_model=StudentSurveyResponse)
def get_survey(
    survey_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StudentSurveyResponse:
    repository = SurveyRepository(db)
    survey = repository.get_by_id(survey_id)
    if survey is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Survey not found.",
        )
    ensure_student_access(current_user, survey.student_id)
    return StudentSurveyResponse.model_validate(survey)


@router.get("/student/{student_id}/latest", response_model=StudentSurveyResponse)
def get_latest_survey_for_student(
    student_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StudentSurveyResponse:
    ensure_student_access(current_user, student_id)
    repository = SurveyRepository(db)
    survey = repository.get_latest_by_student(student_id)
    if survey is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No survey found for this student.",
        )
    return StudentSurveyResponse.model_validate(survey)
