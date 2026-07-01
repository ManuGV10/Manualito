"""Servicios de aplicación para operaciones sobre manuales."""

import logging
from pathlib import Path
from typing import List

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.manual import Manual, ManualRagStatus, ManualStatus, ManualVisibility
from app.schemas.manual import ManualCreate, ManualUpdate, ManualVisibilityUpdate
from app.services import manual_chunks_repo, manual_pages_repo, manual_repo
from app.services.guest_session_service import (
    SessionActor,
    register_guest_manual_created,
    require_guest_capacity_for_manual,
)
from app.services.embedding_service_local import LocalE5EmbeddingService
from app.services.manual_access_service import ensure_manual_access, ensure_manual_owner, get_manual_or_404
from app.services.manual_indexing_service import ManualIndexingService
from app.services.manual_llm_service import ManualLLMService
from app.services.manual_processing_service import process_images, process_pdf
from app.services.storage_service import StorageService
from app.services.vector_store_service import VectorStoreService

ALLOWED_PDF_EXTENSIONS = {".pdf"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".heic"}
logger = logging.getLogger(__name__)


def create_manual(db: Session, actor: SessionActor, data: ManualCreate) -> Manual:
    """Crea un manual privado o temporal según el actor de sesión."""

    title = data.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="El título del manual no puede estar vacío.")

    if actor.user is not None:
        manual = manual_repo.create(
            db,
            title,
            owner_id=actor.user.id,
            visibility=ManualVisibility.PRIVATE,
        )
    elif actor.guest_session is not None:
        require_guest_capacity_for_manual(actor.guest_session)
        manual = manual_repo.create(
            db,
            title,
            guest_session_id=actor.guest_session.id,
            visibility=ManualVisibility.TEMPORARY,
        )
    else:
        raise HTTPException(status_code=401, detail="Debe iniciar sesión o continuar como invitado.")

    db.commit()
    db.refresh(manual)

    if actor.guest_session is not None:
        register_guest_manual_created(db, actor.guest_session)

    return manual


def get_manual_accessible(db: Session, manual_id: int, actor: SessionActor | None) -> Manual:
    """Recupera un manual accesible para el actor o visible públicamente."""

    return ensure_manual_access(db, manual_id, actor)


def list_manuals(db: Session, actor: SessionActor, skip: int = 0, limit: int = 100) -> list[Manual]:
    """Lista manuales privados del usuario o temporales del invitado."""

    if actor.user is not None:
        return manual_repo.list_by_owner(db, actor.user.id, skip, limit)
    if actor.guest_session is not None:
        return manual_repo.list_by_guest_session(db, actor.guest_session.id, skip, limit)
    raise HTTPException(status_code=401, detail="Debe iniciar sesión o continuar como invitado.")


def list_public_manuals(db: Session, skip: int = 0, limit: int = 100, title_query: str | None = None) -> list[Manual]:
    """Lista manuales del repositorio público."""

    return manual_repo.list_public(db, skip=skip, limit=limit, title_query=title_query)


def update_manual(db: Session, actor: SessionActor, manual_id: int, data: ManualUpdate) -> Manual:
    """Actualiza campos editables de un manual propiedad del actor actual."""

    manual = ensure_manual_owner(db, manual_id, actor)

    title = data.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="El título no puede estar vacío")

    manual_repo.update(db, manual, title=title)

    db.commit()
    db.refresh(manual)
    return manual


def update_manual_visibility(
    db: Session,
    actor: SessionActor,
    manual_id: int,
    payload: ManualVisibilityUpdate,
) -> Manual:
    """Cambia la visibilidad de un manual del usuario."""

    if actor.user is None:
        raise HTTPException(
            status_code=403,
            detail="Solo los usuarios registrados pueden cambiar la visibilidad de un manual.",
        )

    manual = ensure_manual_owner(db, manual_id, actor)

    if manual.guest_session_id is not None:
        raise HTTPException(
            status_code=403,
            detail="Los manuales temporales no pueden cambiar su visibilidad.",
        )

    if payload.visibility == ManualVisibility.PUBLIC and (
        manual.status != ManualStatus.READY or manual.rag_status != ManualRagStatus.READY
    ):
        raise HTTPException(
            status_code=409,
            detail="Solo se puede publicar un manual cuando OCR y RAG estén completamente listos.",
        )

    manual_repo.update(db, manual, visibility=payload.visibility)
    db.commit()
    db.refresh(manual)
    return manual


def request_manual_publication(
    db: Session,
    actor: SessionActor,
    manual_id: int,
) -> Manual:
    """Solicita la publicación de un manual y lo hace público si supera las validaciones MVP."""

    if actor.user is None:
        raise HTTPException(
            status_code=403,
            detail="Solo los usuarios registrados pueden solicitar la publicación de un manual.",
        )

    manual = ensure_manual_owner(db, manual_id, actor)

    if manual.guest_session_id is not None or manual.visibility == ManualVisibility.TEMPORARY:
        raise HTTPException(
            status_code=403,
            detail="Los manuales temporales no pueden entrar en el flujo de publicación.",
        )

    if manual.visibility == ManualVisibility.PUBLIC:
        return manual

    if manual.status != ManualStatus.READY or manual.rag_status != ManualRagStatus.READY:
        raise HTTPException(
            status_code=409,
            detail="El manual todavía no puede solicitar publicación porque OCR y RAG deben estar completamente listos.",
        )

    manual_repo.update(db, manual, visibility=ManualVisibility.PUBLIC)
    db.commit()
    db.refresh(manual)
    return manual


def request_manual_repository_withdrawal(
    db: Session,
    actor: SessionActor,
    manual_id: int,
) -> Manual:
    """Solicita retirar un manual del repositorio y lo devuelve a privado en MVP."""

    if actor.user is None:
        raise HTTPException(
            status_code=403,
            detail="Solo los usuarios registrados pueden solicitar la retirada de un manual público.",
        )

    manual = ensure_manual_owner(db, manual_id, actor)

    if manual.visibility == ManualVisibility.TEMPORARY or manual.guest_session_id is not None:
        raise HTTPException(
            status_code=403,
            detail="Los manuales temporales no participan en el repositorio público.",
        )

    if manual.visibility != ManualVisibility.PUBLIC:
        raise HTTPException(
            status_code=409,
            detail="Solo se puede retirar del repositorio un manual que ya sea público.",
        )

    manual_repo.update(db, manual, visibility=ManualVisibility.PRIVATE)
    db.commit()
    db.refresh(manual)
    return manual


def delete_manual(db: Session, actor: SessionActor, manual_id: int) -> None:
    """Elimina un manual del actor y sus recursos asociados."""

    manual = ensure_manual_owner(db, manual_id, actor)

    if actor.guest_session is not None or manual.visibility == ManualVisibility.TEMPORARY:
        raise HTTPException(
            status_code=403,
            detail="Los manuales temporales de invitado no se pueden eliminar manualmente.",
        )

    if manual.visibility == ManualVisibility.PUBLIC:
        raise HTTPException(
            status_code=409,
            detail="Antes de eliminar un manual público debes solicitar su retirada del repositorio.",
        )

    storage = StorageService(settings.STORAGE_DIR)
    vector_store = VectorStoreService()

    try:
        vector_store.delete_manual_chunks(manual_id)
        manual_chunks_repo.delete_by_manual_id(db, manual_id)
        manual_pages_repo.delete_by_manual_id(db, manual_id)
        manual_repo.delete(db, manual)
        db.flush()

        storage.delete_manual_dirs(manual_id)

        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error al eliminar manual: {str(exc)}")


def _reset_manual_processing_state(db: Session, manual: Manual) -> None:
    """Resetea OCR/RAG previo para una nueva carga del manual."""

    vector_store = VectorStoreService()

    vector_store.delete_manual_chunks(manual.id)
    manual_chunks_repo.delete_by_manual_id(db, manual.id)
    manual_pages_repo.delete_by_manual_id(db, manual.id)
    manual_repo.reset_for_new_upload(manual)


def upload_manual_pdf(db: Session, actor: SessionActor, manual_id: int, pdf: UploadFile) -> Manual:
    """Valida y guarda un PDF subido para procesamiento posterior."""

    manual = ensure_manual_owner(db, manual_id, actor)

    if pdf is None:
        raise HTTPException(status_code=400, detail="Debe subir un PDF.")

    file_extension = Path(pdf.filename).suffix.lower()
    if file_extension not in ALLOWED_PDF_EXTENSIONS:
        raise HTTPException(status_code=400, detail="El archivo debe ser un PDF.")

    max_size = settings.MAX_PDF_SIZE_MB * 1024 * 1024
    if pdf.size and pdf.size > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"El archivo no puede exceder {settings.MAX_PDF_SIZE_MB}MB.",
        )

    storage = StorageService(settings.STORAGE_DIR)
    manual_dir, original_dir, _, _ = storage.create_manual_dirs(manual_id)

    try:
        _reset_manual_processing_state(db, manual)
        storage.clear_manual_generated_dirs(manual_id)

        original_pdf = original_dir / "manual.pdf"
        if original_pdf.exists():
            original_pdf.unlink()

        storage.save_upload_file(pdf, original_pdf)

        manual.status = ManualStatus.UPLOADED
        manual.storage_path = str(manual_dir)

        db.commit()
        db.refresh(manual)
        return manual
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()

        manual.status = ManualStatus.ERROR
        manual.error_message = f"Error al subir archivos: {str(exc)}"
        db.commit()
        raise HTTPException(status_code=500, detail=manual.error_message)


def upload_manual_images(db: Session, actor: SessionActor, manual_id: int, images: List[UploadFile]) -> Manual:
    """Valida y guarda imágenes subidas para OCR posterior."""

    manual = ensure_manual_owner(db, manual_id, actor)

    if not images:
        raise HTTPException(status_code=400, detail="Debe subir al menos una imagen.")

    if len(images) > settings.MAX_UPLOAD_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"No se pueden subir más de {settings.MAX_UPLOAD_FILES} archivos a la vez.",
        )

    storage = StorageService(settings.STORAGE_DIR)
    manual_dir, original_dir, pages_dir, _ = storage.create_manual_dirs(manual_id)

    try:
        _reset_manual_processing_state(db, manual)
        storage.clear_manual_generated_dirs(manual_id)
        storage.clear_dir(original_dir)

        for i, image in enumerate(images, start=1):
            extension = Path(image.filename).suffix.lower()

            if extension not in ALLOWED_IMAGE_EXTENSIONS:
                allowed = ", ".join(ALLOWED_IMAGE_EXTENSIONS)
                raise HTTPException(
                    status_code=400,
                    detail=f"Extensión no permitida: {extension}. Permitidas: {allowed}",
                )

            max_size = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024
            if image.size and image.size > max_size:
                raise HTTPException(
                    status_code=400,
                    detail=f"El archivo no puede exceder {settings.MAX_IMAGE_SIZE_MB}MB.",
                )

            src = original_dir / image.filename
            dst = pages_dir / f"page_{i:03d}.png"

            storage.save_upload_file(image, src)
            storage.normalize_image_to_png(src, dst)

        manual.status = ManualStatus.UPLOADED
        manual.storage_path = str(manual_dir)
        db.commit()
        db.refresh(manual)
        return manual
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()

        manual.status = ManualStatus.ERROR
        manual.error_message = f"Error al subir imágenes: {str(exc)}"
        db.commit()

        raise HTTPException(status_code=500, detail=manual.error_message)


def start_manual_processing(db: Session, actor: SessionActor, manual_id: int) -> Manual:
    """Valida que el manual tenga archivos subidos y quede listo para arrancar el pipeline."""

    manual = ensure_manual_owner(db, manual_id, actor)

    if manual.status not in {ManualStatus.UPLOADED, ManualStatus.ERROR, ManualStatus.CREATED}:
        raise HTTPException(
            status_code=409,
            detail="Este manual no está en un estado válido para iniciar el procesamiento.",
        )

    storage = StorageService(settings.STORAGE_DIR)
    original_dir = storage.get_original_dir(manual_id)
    pages_dir = storage.get_pages_dir(manual_id)

    pdf_path = original_dir / "manual.pdf"
    image_paths = sorted(pages_dir.glob("page_*"))

    if not pdf_path.exists() and not image_paths:
        raise HTTPException(
            status_code=409,
            detail="No hay archivos subidos para procesar este manual.",
        )

    manual.status = (
        ManualStatus.OCR_COMPLETED
        if manual.rag_status == ManualRagStatus.READY
        else ManualStatus.UPLOADED
    )
    manual.error_message = None
    db.commit()
    db.refresh(manual)
    return manual


def dispatch_manual_processing_background(manual_id: int) -> None:
    """Decide si el manual debe procesarse como PDF o como conjunto de imágenes."""

    db = SessionLocal()
    try:
        manual = get_manual_or_404(db, manual_id)

        if manual.rag_status == ManualRagStatus.READY:
            finalize_manual_summary_background(manual_id)
            return
    finally:
        db.close()

    storage = StorageService(settings.STORAGE_DIR)
    original_dir = storage.get_original_dir(manual_id)
    pages_dir = storage.get_pages_dir(manual_id)

    pdf_path = original_dir / "manual.pdf"
    image_paths = sorted(pages_dir.glob("page_*"))

    if pdf_path.exists():
        process_manual_pdf_background(manual_id)
        return

    if image_paths:
        process_manual_images_background(manual_id)
        return

    db = SessionLocal()
    try:
        manual = get_manual_or_404(db, manual_id)
        manual.status = ManualStatus.ERROR
        manual.error_message = "No hay archivos disponibles para procesar este manual."
        db.commit()
    finally:
        db.close()


def _build_user_facing_processing_error(stage: str, exc: Exception) -> str:
    """Traduce errores internos del pipeline a mensajes aptos para interfaz."""

    detail = str(exc).strip()
    detail_lower = detail.lower()

    if "failed to open file" in detail_lower or "cannot open empty document" in detail_lower:
        return (
            "No se pudo abrir el PDF subido. Comprueba que el archivo sea un PDF válido "
            "y vuelve a subirlo."
        )

    if "no se pudo importar paddleocr" in detail_lower:
        return (
            "El motor OCR no está disponible temporalmente en el servidor. "
            "Inténtalo más tarde."
        )

    if "tts de google cloud fallo" in detail_lower:
        return "No se pudo completar el audio solicitado en este momento."

    stage_labels = {
        "pdf": "No se pudo completar el procesamiento del PDF subido.",
        "images": "No se pudo completar el procesamiento de las imágenes subidas.",
        "index_pdf": "El manual se procesó, pero falló la indexación semántica posterior.",
        "index_images": "Las imágenes se procesaron, pero falló la indexación semántica posterior.",
        "summary": "El manual se indexó, pero no se pudo generar el resumen final.",
        "pdf_unexpected": "Se produjo un error inesperado al procesar el PDF.",
        "images_unexpected": "Se produjo un error inesperado al procesar las imágenes.",
    }
    return stage_labels.get(stage, "Se produjo un error durante el procesamiento del manual.")


def finalize_manual_summary_background(manual_id: int) -> None:
    """Genera el resumen persistido y marca el manual como listo para consulta."""

    db = SessionLocal()
    try:
        manual = get_manual_or_404(db, manual_id)
        manual.error_message = None
        db.commit()

        service = ManualLLMService()
        service.generate_manual_summary(
            db,
            manual_id=manual_id,
            actor=None,
            require_ready_status=False,
        )

        manual = get_manual_or_404(db, manual_id)
        manual.status = ManualStatus.READY
        manual.error_message = None
        db.commit()
    except Exception as exc:
        logger.exception("Fallo generando el resumen final del manual %s", manual_id)
        manual = get_manual_or_404(db, manual_id)
        manual.status = ManualStatus.ERROR
        manual.error_message = _build_user_facing_processing_error("summary", exc)
        db.commit()
    finally:
        db.close()


def process_manual_pdf_background(manual_id: int) -> None:
    """Ejecuta en background el pipeline OCR para un PDF ya subido."""

    db = SessionLocal()
    try:
        manual = get_manual_or_404(db, manual_id)
        manual.status = ManualStatus.PROCESSING
        db.commit()

        storage = StorageService(settings.STORAGE_DIR)
        pdf_path = storage.get_original_dir(manual_id) / "manual.pdf"

        manual.status = ManualStatus.OCR_RUNNING
        db.commit()

        try:
            process_pdf(db, manual_id, pdf_path)
        except Exception as exc:
            logger.exception("Fallo procesando PDF del manual %s", manual_id)
            manual = get_manual_or_404(db, manual_id)
            manual.status = ManualStatus.ERROR
            manual.error_message = _build_user_facing_processing_error("pdf", exc)
            db.commit()
            return

        manual.status = ManualStatus.OCR_COMPLETED
        db.commit()

        try:
            modelo = LocalE5EmbeddingService()
            service = ManualIndexingService(embedding_service=modelo)
            service.index_manual(db, manual_id)
        except Exception as exc:
            logger.exception("Fallo indexando manual %s tras procesar PDF", manual_id)
            manual = get_manual_or_404(db, manual_id)
            manual.status = ManualStatus.ERROR
            manual.error_message = _build_user_facing_processing_error("index_pdf", exc)
            db.commit()
            return

        try:
            finalize_manual_summary_background(manual_id)
        except Exception:
            return

    except Exception as exc:
        logger.exception("Error inesperado procesando PDF del manual %s", manual_id)
        manual = get_manual_or_404(db, manual_id)
        manual.status = ManualStatus.ERROR
        manual.error_message = _build_user_facing_processing_error("pdf_unexpected", exc)
        db.commit()
    finally:
        db.close()


def process_manual_images_background(manual_id: int) -> None:
    """Ejecuta en background el pipeline OCR para imágenes ya subidas."""

    db = SessionLocal()
    try:
        manual = get_manual_or_404(db, manual_id)
        manual.status = ManualStatus.PROCESSING
        db.commit()

        storage = StorageService(settings.STORAGE_DIR)
        pages_dir = storage.get_pages_dir(manual_id)
        image_paths = sorted(pages_dir.glob("page_*"))

        manual.status = ManualStatus.OCR_RUNNING
        db.commit()

        try:
            process_images(db, image_paths, manual_id)
        except Exception as exc:
            logger.exception("Fallo procesando imágenes del manual %s", manual_id)
            manual = get_manual_or_404(db, manual_id)
            manual.status = ManualStatus.ERROR
            manual.error_message = _build_user_facing_processing_error("images", exc)
            db.commit()
            return

        manual.status = ManualStatus.OCR_COMPLETED
        db.commit()

        try:
            modelo = LocalE5EmbeddingService()
            service = ManualIndexingService(embedding_service=modelo)
            service.index_manual(db, manual_id)
        except Exception as exc:
            logger.exception("Fallo indexando manual %s tras procesar imágenes", manual_id)
            manual = get_manual_or_404(db, manual_id)
            manual.status = ManualStatus.ERROR
            manual.error_message = _build_user_facing_processing_error("index_images", exc)
            db.commit()
            return

        try:
            finalize_manual_summary_background(manual_id)
        except Exception:
            return

    except Exception as exc:
        logger.exception("Error inesperado procesando imágenes del manual %s", manual_id)
        manual = get_manual_or_404(db, manual_id)
        manual.status = ManualStatus.ERROR
        manual.error_message = _build_user_facing_processing_error("images_unexpected", exc)
        db.commit()
    finally:
        db.close()
