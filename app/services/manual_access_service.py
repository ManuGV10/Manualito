"""Reglas de acceso a manuales según ownership y visibilidad."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.manual import Manual, ManualVisibility
from app.services import manual_repo
from app.services.guest_session_service import SessionActor


def get_manual_or_404(db: Session, manual_id: int) -> Manual:
    """Obtiene un manual o lanza 404 si no existe."""

    manual = manual_repo.get_by_id(db, manual_id)
    if manual is None:
        raise HTTPException(status_code=404, detail="Manual no encontrado.")
    return manual


def ensure_manual_owner(db: Session, manual_id: int, actor: SessionActor) -> Manual:
    """Exige que el manual pertenezca al actor actual."""

    manual = get_manual_or_404(db, manual_id)
    if actor.user is not None and manual.owner_id == actor.user.id:
        return manual
    if actor.guest_session is not None and manual.guest_session_id == actor.guest_session.id:
        return manual
    raise HTTPException(status_code=404, detail="Manual no encontrado.")


def ensure_manual_access(db: Session, manual_id: int, actor: SessionActor | None) -> Manual:
    """Permite acceso al actor propietario o a cualquier usuario si el manual es público."""

    manual = get_manual_or_404(db, manual_id)
    if manual.visibility == ManualVisibility.PUBLIC:
        return manual

    if actor is not None and actor.user is not None and manual.owner_id == actor.user.id:
        return manual

    if actor is not None and actor.guest_session is not None and manual.guest_session_id == actor.guest_session.id:
        return manual

    raise HTTPException(status_code=404, detail="Manual no encontrado.")


def list_public_manuals(db: Session, skip: int = 0, limit: int = 100, title_query: str | None = None) -> list[Manual]:
    """Lista manuales visibles en el repositorio público."""

    return manual_repo.list_public(db, skip=skip, limit=limit, title_query=title_query)
