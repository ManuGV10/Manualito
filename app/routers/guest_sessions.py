"""Endpoints HTTP para sesiones invitadas temporales."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.guest_session import GuestSession
from app.schemas.auth import GuestSessionRead, GuestSessionTokenRead
from app.services.auth_dependencies import get_current_guest_session
from app.services.guest_session_service import create_guest_session

router = APIRouter(prefix="/guest-sessions", tags=["guest_sessions"])
db_dependency = Annotated[Session, Depends(get_db)]
current_guest_dependency = Annotated[GuestSession, Depends(get_current_guest_session)]


@router.post("/", response_model=GuestSessionTokenRead, status_code=201)
def create_guest_session_endpoint(db: db_dependency):
    """Crea una sesión invitada real para operar en modo temporal."""

    session, token = create_guest_session(db)
    return GuestSessionTokenRead(guest_token=token, session=session)


@router.get("/me", response_model=GuestSessionRead)
def get_current_guest_session_endpoint(current_guest_session: current_guest_dependency):
    """Devuelve la sesión invitada actual validada por el backend."""

    return current_guest_session
