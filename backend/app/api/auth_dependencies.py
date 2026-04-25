from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import hash_session_token
from app.database.connection import get_db
from app.models.user import User
from app.repositories.auth_session_repository import AuthSessionRepository


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    session_repository = AuthSessionRepository(db)
    auth_session = session_repository.get_by_token_hash(hash_session_token(token))
    if auth_session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )

    if auth_session.expires_at <= datetime.now(UTC):
        session_repository.delete_by_token_hash(auth_session.token_hash)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
        )

    return auth_session.user


def require_teacher_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "docente":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Teacher role required.",
        )
    return current_user


def ensure_student_access(current_user: User, student_id: UUID) -> None:
    if current_user.role == "docente":
        return
    if current_user.student_id != student_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this student resource.",
        )
