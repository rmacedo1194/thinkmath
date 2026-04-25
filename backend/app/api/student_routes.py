from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth_dependencies import ensure_student_access, get_current_user, require_teacher_user
from app.database.connection import get_db
from app.models.user import User
from app.repositories.student_repository import StudentRepository
from app.schemas.student_schema import StudentCreate, StudentResponse


router = APIRouter(prefix="/students", tags=["students"])


@router.post("", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
def create_student(
    payload: StudentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_teacher_user),
) -> StudentResponse:
    _ = current_user
    repository = StudentRepository(db)
    student = repository.create(payload)
    return StudentResponse.model_validate(student)


@router.get("", response_model=list[StudentResponse])
def list_students(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_teacher_user),
) -> list[StudentResponse]:
    _ = current_user
    repository = StudentRepository(db)
    return [StudentResponse.model_validate(student) for student in repository.list_all()]


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StudentResponse:
    ensure_student_access(current_user, student_id)
    repository = StudentRepository(db)
    student = repository.get_by_id(student_id)
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )
    return StudentResponse.model_validate(student)
