"""Repositorio de acceso a datos para manuales."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.manual import Manual, ManualRagStatus, ManualStatus, ManualVisibility


def create(
    db: Session,
    title: str,
    *,
    owner_id: int | None = None,
    guest_session_id: int | None = None,
    visibility: ManualVisibility = ManualVisibility.PRIVATE,
) -> Manual:
    """Crea un manual en base de datos."""

    manual = Manual(
        title=title,
        owner_id=owner_id,
        guest_session_id=guest_session_id,
        visibility=visibility,
    )
    db.add(manual)
    return manual


def get_by_id(db: Session, manual_id: int) -> Manual | None:
    """Obtiene un manual por su identificador."""

    return db.query(Manual).filter(Manual.id == manual_id).first()


def list_by_owner(db: Session, owner_id: int, skip: int = 0, limit: int = 100) -> list[Manual]:
    """Lista manuales de un propietario con paginación."""

    return (
        db.query(Manual)
        .filter(Manual.owner_id == owner_id)
        .order_by(Manual.updated_at.desc(), Manual.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def list_by_guest_session(
    db: Session,
    guest_session_id: int,
    skip: int = 0,
    limit: int = 100,
) -> list[Manual]:
    """Lista manuales temporales pertenecientes a una sesión invitada."""

    return (
        db.query(Manual)
        .filter(Manual.guest_session_id == guest_session_id)
        .order_by(Manual.updated_at.desc(), Manual.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def count_by_guest_session(db: Session, guest_session_id: int) -> int:
    """Cuenta manuales temporales activos pertenecientes a una sesión invitada."""

    return (
        db.query(Manual)
        .filter(Manual.guest_session_id == guest_session_id)
        .count()
    )


def list_public(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 100,
    title_query: str | None = None,
) -> list[Manual]:
    """Lista manuales visibles en el repositorio público."""

    query = db.query(Manual).filter(
        Manual.visibility == ManualVisibility.PUBLIC,
        Manual.status == ManualStatus.READY,
        Manual.rag_status == ManualRagStatus.READY,
    )

    if title_query:
        pattern = f"%{title_query.strip()}%"
        query = query.filter(Manual.title.ilike(pattern))

    return query.order_by(Manual.updated_at.desc(), Manual.id.desc()).offset(skip).limit(limit).all()


def update(
    db: Session,
    manual: Manual,
    *,
    title: str | None = None,
    visibility: ManualVisibility | None = None,
) -> Manual:
    """Actualiza campos editables de un manual."""

    if title is not None:
        manual.title = title

    if visibility is not None:
        manual.visibility = visibility

    return manual


def delete(db: Session, manual: Manual) -> None:
    """Elimina un manual de la base de datos."""

    db.delete(manual)


def set_rag_indexing(manual: Manual) -> None:
    """Marca un manual como en proceso de indexación RAG."""

    manual.rag_status = ManualRagStatus.INDEXING
    manual.rag_error_message = None


def set_rag_not_started(manual: Manual) -> None:
    """Marca un manual como no iniciado en el proceso de indexación RAG."""

    manual.rag_status = ManualRagStatus.NOT_STARTED
    manual.rag_error_message = None
    manual.rag_last_indexed_at = None


def set_rag_ready(manual: Manual, rag_index_version: int) -> None:
    """Marca un manual como listo en el proceso de indexación RAG."""

    manual.rag_status = ManualRagStatus.READY
    manual.rag_error_message = None
    manual.rag_last_indexed_at = datetime.now(timezone.utc)
    manual.rag_index_version = rag_index_version


def set_rag_error(db: Session, manual_id: int, exc: Exception) -> None:
    """Marca un manual como con error en el proceso de indexación RAG."""

    manual = get_by_id(db, manual_id)
    manual.rag_status = ManualRagStatus.ERROR
    manual.rag_error_message = str(exc)


def reset_for_new_upload(manual: Manual) -> None:
    """Reinicia los campos de un manual para un nuevo proceso de carga, OCR e indexación RAG."""

    manual.status = ManualStatus.CREATED
    manual.error_message = None
    manual.total_pages = None
    manual.processed_pages = 0
    manual.language = None

    manual.rag_status = ManualRagStatus.NOT_STARTED
    manual.rag_error_message = None
    manual.rag_index_version = None
    manual.rag_last_indexed_at = None


def set_processing(manual: Manual) -> None:
    """Marca un manual como en proceso de carga antes de iniciar OCR."""

    manual.status = ManualStatus.PROCESSING
    manual.error_message = None


def set_ocr_running(manual: Manual) -> None:
    """Marca un manual como en proceso de OCR."""

    manual.status = ManualStatus.OCR_RUNNING
    manual.error_message = None


def set_ocr_completed(manual: Manual) -> None:
    """Marca un manual como con OCR completado."""

    manual.status = ManualStatus.OCR_COMPLETED
    manual.error_message = None


def set_ready(manual: Manual) -> None:
    """Marca un manual como listo para consulta después de completar OCR e indexación RAG."""

    manual.status = ManualStatus.READY
    manual.error_message = None


def set_error(manual: Manual, message: str) -> None:
    """Marca un manual como con error en el proceso de carga u OCR."""

    manual.status = ManualStatus.ERROR
    manual.error_message = message
