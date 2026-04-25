from __future__ import annotations

from sqlalchemy.orm import Session, joinedload

from app.models.auth_session import AuthSession


class AuthSessionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_token_hash(self, token_hash: str) -> AuthSession | None:
        return (
            self.db.query(AuthSession)
            .options(joinedload(AuthSession.user))
            .filter(AuthSession.token_hash == token_hash)
            .first()
        )

    def delete_by_token_hash(self, token_hash: str) -> None:
        session = self.db.query(AuthSession).filter(AuthSession.token_hash == token_hash).first()
        if session is None:
            return
        self.db.delete(session)
        self.db.commit()
