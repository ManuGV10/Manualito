"""Lógica de negocio para sesiones invitadas temporales."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.guest_session import GuestSession
from app.models.user import User
from app.services import guest_session_repo


class InvalidGuestSessionError(Exception):
    """Señala un token de sesión invitada inválido o expirado."""


@dataclass(frozen=True)
class SessionActor:
    """Actor actual de la request: invitado o usuario autenticado."""

    user: User | None = None
    guest_session: GuestSession | None = None

    @property
    def is_authenticated(self) -> bool:
        return self.user is not None

    @property
    def is_guest(self) -> bool:
        return self.guest_session is not None

    @property
    def is_present(self) -> bool:
        return self.is_authenticated or self.is_guest

    @property
    def mode(self) -> str | None:
        if self.is_authenticated:
            return "authenticated"
        if self.is_guest:
            return "guest"
        return None


def create_guest_session(db: Session) -> tuple[GuestSession, str]:
    """Crea una sesión invitada y devuelve el token opaco en claro."""

    raw_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=settings.GUEST_SESSION_TTL_HOURS)

    guest_session = guest_session_repo.create(
        db,
        session_token_hash=_hash_guest_token(raw_token),
        expires_at=expires_at,
    )
    db.commit()
    db.refresh(guest_session)
    return guest_session, raw_token


def get_guest_session_from_token(db: Session, token: str) -> GuestSession:
    """Recupera y valida una sesión invitada a partir del token opaco."""

    if not token or not token.strip():
        raise InvalidGuestSessionError("Token de sesión invitada vacío.")

    guest_session = guest_session_repo.get_by_token_hash(db, _hash_guest_token(token.strip()))
    if guest_session is None:
        raise InvalidGuestSessionError("Sesión invitada no encontrada.")

    now = datetime.now(timezone.utc)
    if not guest_session.is_active:
        raise InvalidGuestSessionError("La sesión invitada ya no está activa.")

    if _ensure_aware(guest_session.expires_at) <= now:
        guest_session_repo.deactivate(guest_session)
        db.commit()
        raise InvalidGuestSessionError("La sesión invitada ha expirado.")

    guest_session_repo.touch(guest_session, last_seen_at=now)
    db.commit()
    db.refresh(guest_session)
    return guest_session


def require_guest_capacity_for_manual(guest_session: GuestSession) -> None:
    """Valida que la sesión todavía puede crear más manuales temporales en total."""

    if guest_session.manuals_created_count >= settings.MAX_GUEST_MANUALS:
        raise HTTPException(
            status_code=409,
            detail="La sesión invitada ha alcanzado el límite de manuales temporales.",
        )


def register_guest_manual_created(db: Session, guest_session: GuestSession) -> None:
    """Incrementa el contador de manuales creados por la sesión invitada."""

    guest_session_repo.increment_manuals_created_count(guest_session)
    db.commit()
    db.refresh(guest_session)


def require_guest_capacity_for_question(guest_session: GuestSession) -> None:
    """Valida que la sesión todavía puede lanzar más preguntas."""

    if guest_session.questions_asked_count >= settings.MAX_GUEST_QUESTIONS:
        raise HTTPException(
            status_code=429,
            detail="La sesión invitada ha alcanzado el límite de preguntas permitido.",
        )


def register_guest_question_asked(db: Session, guest_session: GuestSession) -> None:
    """Incrementa el contador de preguntas realizadas por la sesión invitada."""

    guest_session_repo.increment_questions_asked_count(guest_session)
    db.commit()
    db.refresh(guest_session)


def _hash_guest_token(token: str) -> str:
    """Hashea el token opaco para no persistirlo en claro."""

    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _ensure_aware(value: datetime) -> datetime:
    """Normaliza datetimes a timezone-aware UTC."""

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
