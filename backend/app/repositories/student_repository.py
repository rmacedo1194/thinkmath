from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.student import Student
from app.schemas.student_schema import StudentCreate


class StudentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, payload: StudentCreate) -> Student:
        student = Student(**payload.model_dump())
        self.db.add(student)
        self.db.commit()
        self.db.refresh(student)
        return student

    def get_by_id(self, student_id: UUID) -> Student | None:
        return self.db.get(Student, student_id)

    def list_all(self) -> list[Student]:
        return self.db.query(Student).order_by(Student.created_at.desc()).all()
