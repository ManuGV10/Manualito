"""Repositorio de acceso a datos para sesiones invitadas."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.guest_session import GuestSession


def create(
    db: Session,
    *,
    session_token_hash: str,
    expires_at: datetime,
) -> GuestSession:
    """Crea una sesión invitada activa."""

    guest_session = GuestSession(
        session_token_hash=session_token_hash,
        expires_at=expires_at,
    )
    db.add(guest_session)
    return guest_session


def get_by_token_hash(db: Session, token_hash: str) -> GuestSession | None:
    """Obtiene una sesión invitada a partir del hash de su token opaco."""

    return (
        db.query(GuestSession)
        .filter(GuestSession.session_token_hash == token_hash)
        .first()
    )


def get_by_id(db: Session, guest_session_id: int) -> GuestSession | None:
    """Obtiene una sesión invitada por ID."""

    return db.query(GuestSession).filter(GuestSession.id == guest_session_id).first()


def touch(guest_session: GuestSession, *, last_seen_at: datetime) -> GuestSession:
    """Actualiza la última actividad de la sesión invitada."""

    guest_session.last_seen_at = last_seen_at
    return guest_session


def increment_manuals_created_count(guest_session: GuestSession) -> GuestSession:
    """Incrementa el contador de manuales creados por la sesión."""

    guest_session.manuals_created_count += 1
    return guest_session


def increment_questions_asked_count(guest_session: GuestSession) -> GuestSession:
    """Incrementa el contador de preguntas realizadas por la sesión."""

    guest_session.questions_asked_count += 1
    return guest_session


def deactivate(guest_session: GuestSession) -> GuestSession:
    """Marca una sesión invitada como inactiva."""

    guest_session.is_active = False
    return guest_session
