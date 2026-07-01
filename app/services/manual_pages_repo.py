"""Repositorio para operaciones CRUD sobre páginas de manuales."""

from sqlalchemy.orm import Session

from app.models.manual_page import ManualPage


def list_by_manual_id(db: Session, manual_id: int) -> list[ManualPage]:
    """Obtiene todas las páginas de un manual ordenadas por número."""
    return (
        db.query(ManualPage)
        .filter(ManualPage.manual_id == manual_id)
        .order_by(ManualPage.page_number.asc())
        .all()
    )


def get_by_manual_id_and_page_number(
    db: Session,
    manual_id: int,
    page_number: int,
) -> ManualPage | None:
    """Obtiene una página por manual y número de página."""
    return (
        db.query(ManualPage)
        .filter(
            ManualPage.manual_id == manual_id,
            ManualPage.page_number == page_number,
        )
        .first()
    )


def create(
    db: Session,
    *,
    manual_id: int,
    page_number: int,
    ocr_text: str | None = None,
    clean_text: str | None = None,
    image_path: str | None = None,
) -> ManualPage:
    """Crea una nueva página de manual."""
    row = ManualPage(
        manual_id=manual_id,
        page_number=page_number,
        ocr_text=ocr_text,
        clean_text=clean_text,
        image_path=image_path,
    )
    db.add(row)
    return row


def update(
    row: ManualPage,
    *,
    ocr_text: str | None = None,
    clean_text: str | None = None,
    image_path: str | None = None,
) -> ManualPage:
    """Actualiza los campos editables de una página de manual."""
    row.ocr_text = ocr_text
    row.clean_text = clean_text
    row.image_path = image_path
    return row


def delete(db: Session, row: ManualPage) -> None:
    """Elimina una página concreta."""
    db.delete(row)


def delete_by_manual_id(db: Session, manual_id: int) -> int:
    """Elimina todas las páginas de un manual.

    Returns:
        int: Número de filas eliminadas.
    """
    return (
        db.query(ManualPage)
        .filter(ManualPage.manual_id == manual_id)
        .delete(synchronize_session=False)
    )

