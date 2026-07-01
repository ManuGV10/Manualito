"""Servicios de acceso y gestión de páginas de manuales."""

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.manual_page import ManualPage
from app.schemas.manual_page import ManualPageRead
from app.services.guest_session_service import SessionActor
from app.services import manual_repo, manual_pages_repo
from app.services.manual_access_service import ensure_manual_access, ensure_manual_owner


def list_manual_pages(db: Session, manual_id: int, actor: SessionActor | None) -> list[ManualPageRead]:
    """Lista las páginas de un manual ordenadas por número.

    Args:
        db: Sesión activa de SQLAlchemy.
        manual_id: Identificador del manual.

    Returns:
        list[ManualPageRead]: Colección de páginas del manual.

    Raises:
        HTTPException: Si el manual no existe.
    """
    ensure_manual_access(db, manual_id, actor)

    return manual_pages_repo.list_by_manual_id(db, manual_id)


def get_manual_page(db: Session, manual_id: int, page_number: int, actor: SessionActor | None) -> ManualPageRead:
    """Obtiene una página concreta de un manual.

    Args:
        db: Sesión activa de SQLAlchemy.
        manual_id: Identificador del manual.
        page_number: Número de página solicitado.

    Returns:
        ManualPageRead: Página encontrada.

    Raises:
        HTTPException: Si la página no existe.
    """
    ensure_manual_access(db, manual_id, actor)

    manual_page = manual_pages_repo.get_by_manual_id_and_page_number(
        db, manual_id, page_number
    )
    if not manual_page:
        raise HTTPException(status_code=404, detail="Página del manual no encontrada")

    return manual_page


def delete_manual_page(db: Session, manual_id: int, page_number: int, actor: SessionActor) -> None:
    """Elimina una página concreta y confirma la transacción.

    Args:
        db: Sesión activa de SQLAlchemy.
        manual_id: Identificador del manual.
        page_number: Número de página a eliminar.
    """
    ensure_manual_owner(db, manual_id, actor)

    manual_page = manual_pages_repo.get_by_manual_id_and_page_number(
        db, manual_id, page_number
    )
    if not manual_page:
        raise HTTPException(status_code=404, detail="Página del manual no encontrada")
    
    manual_pages_repo.delete(db, manual_page)
    db.commit()


def delete_pages_for_manual(db: Session, manual_id: int) -> None:
    """Elimina todas las páginas asociadas a un manual.

    Args:
        db: Sesión activa de SQLAlchemy.
        manual_id: Identificador del manual.

    Raises:
        HTTPException: Si el manual no existe.
    """
    manual = manual_repo.get_by_id(db, manual_id)
    if manual is None:
        raise HTTPException(status_code=404, detail="Manual no encontrado")
    
    manual_pages_repo.delete_by_manual_id(db, manual_id)
    db.commit()


def create_or_update_manual_page(
    db: Session,
    manual_id: int,
    page_number: int,
    *,
    ocr_text: str | None = None,
    clean_text: str | None = None,
    image_path: str | None = None,
) -> ManualPage:
    """Crea o actualiza una página de manual dentro de la misma transacción.

    Args:
        db: Sesión activa de SQLAlchemy.
        manual_id: Identificador del manual.
        page_number: Número de página.
        ocr_text: Texto OCR crudo.
        clean_text: Texto limpiado.
        image_path: Ruta de la imagen asociada.

    Returns:
        ManualPage: Instancia persistida (nueva o existente).

    Raises:
        HTTPException: Si el manual no existe.
    """
    manual = manual_repo.get_by_id(db, manual_id)
    if manual is None:
        raise HTTPException(status_code=404, detail="Manual no encontrado")

    row = manual_pages_repo.get_by_manual_id_and_page_number(db, manual_id, page_number)

    if row is None:
        row = manual_pages_repo.create(
            db,
            manual_id=manual_id,
            page_number=page_number,
            ocr_text=ocr_text,
            clean_text=clean_text,
            image_path=image_path,
        )
    else:
        row = manual_pages_repo.update(
            row,
            ocr_text=ocr_text,
            clean_text=clean_text,
            image_path=image_path
        )

    db.flush()
    return row
