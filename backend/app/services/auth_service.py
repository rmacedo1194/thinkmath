from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    build_session_expiry,
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)
from app.models.auth_session import AuthSession
from app.models.student import Student
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth_schema import AuthLoginRequest, AuthRegisterRequest, AuthTokenResponse, AuthUserResponse


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repository = UserRepository(db)
        self.settings = get_settings()

    def register(self, payload: AuthRegisterRequest) -> AuthTokenResponse:
        if self.user_repository.get_by_email(payload.email) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists.",
            )
        if not payload.courses:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="At least one course is required.",
            )

        student: Student | None = None
        if payload.role == "alumno":
            student = Student(
                name=payload.name,
                section=payload.courses[0],
            )
            self.db.add(student)
            self.db.flush()

        user_kwargs = {
            "student_id": student.id if student is not None else None,
            "name": payload.name,
            "email": str(payload.email).lower(),
            "password_hash": hash_password(payload.password),
            "role": payload.role,
            "courses": payload.courses,
        }
        if student is not None:
            user_kwargs["id"] = student.id

        user = User(**user_kwargs)
        self.db.add(user)
        self.db.flush()

        token = generate_session_token()
        auth_session = AuthSession(
            user_id=user.id,
            token_hash=hash_session_token(token),
            created_at=datetime.now(UTC),
            expires_at=build_session_expiry(self.settings.auth_session_ttl_hours),
        )
        self.db.add(auth_session)
        self.db.commit()
        self.db.refresh(user)

        return AuthTokenResponse(
            access_token=token,
            user=AuthUserResponse.model_validate(user),
        )

    def login(self, payload: AuthLoginRequest) -> AuthTokenResponse:
        user = self.user_repository.get_by_email(str(payload.email).lower())
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        token = generate_session_token()
        auth_session = AuthSession(
            user_id=user.id,
            token_hash=hash_session_token(token),
            created_at=datetime.now(UTC),
            expires_at=build_session_expiry(self.settings.auth_session_ttl_hours),
        )
        self.db.add(auth_session)
        self.db.commit()
        self.db.refresh(user)

        return AuthTokenResponse(
            access_token=token,
            user=AuthUserResponse.model_validate(user),
        )
