from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.auth_dependencies import get_current_user, oauth2_scheme
from app.core.security import hash_session_token
from app.database.connection import get_db
from app.models.user import User
from app.repositories.auth_session_repository import AuthSessionRepository
from app.schemas.auth_schema import (
    AuthLoginRequest,
    AuthLogoutResponse,
    AuthRegisterRequest,
    AuthTokenResponse,
    AuthUserResponse,
)
from app.services.auth_service import AuthService


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthTokenResponse)
def register(payload: AuthRegisterRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    return AuthService(db).register(payload)


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: AuthLoginRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    return AuthService(db).login(payload)


@router.get("/me", response_model=AuthUserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> AuthUserResponse:
    return AuthUserResponse.model_validate(current_user)


@router.post("/logout", response_model=AuthLogoutResponse)
def logout(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AuthLogoutResponse:
    _ = current_user
    AuthSessionRepository(db).delete_by_token_hash(hash_session_token(token))
    return AuthLogoutResponse(detail="Logged out successfully.")
