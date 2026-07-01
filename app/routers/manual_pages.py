"""Endpoints HTTP para consulta y eliminación de páginas de manual."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.manual_page import ManualPageRead
from app.services.auth_dependencies import get_current_session_actor, get_optional_session_actor
from app.services import manual_pages_service
from app.services.guest_session_service import SessionActor

router = APIRouter(prefix="/manuals/{manual_id}/pages", tags=["manual_pages"])
db_dependency = Annotated[Session, Depends(get_db)]
current_actor_dependency = Annotated[SessionActor, Depends(get_current_session_actor)]
optional_actor_dependency = Annotated[SessionActor, Depends(get_optional_session_actor)]


@router.get("/", response_model=list[ManualPageRead])
def list_manual_pages(manual_id: int, db: db_dependency, actor: optional_actor_dependency):
    """Lista todas las páginas de un manual.

    Args:
        manual_id: Identificador del manual.
        db: Sesión de base de datos inyectada.

    Returns:
        list[ManualPageRead]: Páginas ordenadas por número.
    """
    return manual_pages_service.list_manual_pages(db, manual_id, actor)


@router.get("/{page_number}", response_model=ManualPageRead)
def get_manual_page(manual_id: int, page_number: int, db: db_dependency, actor: optional_actor_dependency):
    """Recupera una página concreta de un manual.

    Args:
        manual_id: Identificador del manual.
        page_number: Número de página dentro del manual.
        db: Sesión de base de datos inyectada.

    Returns:
        ManualPageRead: Página encontrada.
    """
    return manual_pages_service.get_manual_page(db, manual_id, page_number, actor)


@router.delete("/{page_number}", status_code=204)
def delete_manual_page(
    manual_id: int,
    page_number: int,
    db: db_dependency,
    actor: current_actor_dependency,
):
    """Elimina una página concreta de un manual.

    Args:
        manual_id: Identificador del manual.
        page_number: Número de página a eliminar.
        db: Sesión de base de datos inyectada.
    """
    manual_pages_service.delete_manual_page(db, manual_id, page_number, actor)
