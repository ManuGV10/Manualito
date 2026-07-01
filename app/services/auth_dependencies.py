"""Dependencias FastAPI para sesiones autenticadas e invitadas."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.guest_session import GuestSession
from app.models.user import User
from app.services.auth_service import InvalidTokenError, get_user_from_token
from app.services.guest_session_service import (
    InvalidGuestSessionError,
    SessionActor,
    get_guest_session_from_token,
)

security = HTTPBearer(auto_error=False)


def get_optional_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    db: Annotated[Session, Depends(get_db)],
) -> User | None:
    """Devuelve el usuario autenticado o `None` si no hay bearer token."""

    if credentials is None:
        return None

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Esquema de autenticación no soportado.")

    try:
        return get_user_from_token(db, credentials.credentials)
    except InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Token inválido o expirado.") from exc


def get_current_user(
    current_user: Annotated[User | None, Depends(get_optional_current_user)],
) -> User:
    """Exige un usuario autenticado y lo devuelve."""

    if current_user is None:
        raise HTTPException(status_code=401, detail="Debe autenticarse para acceder a este recurso.")
    return current_user


def get_optional_current_guest_session(
    db: Annotated[Session, Depends(get_db)],
    guest_token: Annotated[str | None, Header(alias="X-Guest-Session")] = None,
) -> GuestSession | None:
    """Devuelve la sesión invitada actual o `None` si no hay cabecera invitada."""

    if guest_token is None:
        return None

    try:
        return get_guest_session_from_token(db, guest_token)
    except InvalidGuestSessionError as exc:
        raise HTTPException(status_code=401, detail="Sesión invitada inválida o expirada.") from exc


def get_current_guest_session(
    guest_session: Annotated[GuestSession | None, Depends(get_optional_current_guest_session)],
) -> GuestSession:
    """Exige una sesión invitada válida y la devuelve."""

    if guest_session is None:
        raise HTTPException(status_code=401, detail="Debe iniciar una sesión invitada para continuar.")
    return guest_session


def get_optional_session_actor(
    current_user: Annotated[User | None, Depends(get_optional_current_user)],
    guest_session: Annotated[GuestSession | None, Depends(get_optional_current_guest_session)],
) -> SessionActor:
    """Devuelve el actor de sesión actual, invitado o autenticado."""

    if current_user is not None and guest_session is not None:
        raise HTTPException(
            status_code=400,
            detail="No puede enviar a la vez una sesión autenticada y una sesión invitada.",
        )

    return SessionActor(user=current_user, guest_session=guest_session)


def get_current_session_actor(
    actor: Annotated[SessionActor, Depends(get_optional_session_actor)],
) -> SessionActor:
    """Exige que la request tenga una sesión válida, invitada o autenticada."""

    if not actor.is_present:
        raise HTTPException(status_code=401, detail="Debe iniciar sesión o continuar como invitado.")
    return actor
