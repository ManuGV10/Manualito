"""Endpoints HTTP para gestión de manuales."""

from typing import Annotated, List

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.manual import ManualCreate, ManualRead, ManualUpdate, ManualVisibilityUpdate
from app.services.auth_dependencies import get_current_session_actor, get_optional_session_actor
from app.services import manual_services
from app.services.guest_session_service import SessionActor

router = APIRouter(prefix="/manuals", tags=["manuals"])
db_dependency = Annotated[Session, Depends(get_db)]
current_actor_dependency = Annotated[SessionActor, Depends(get_current_session_actor)]
optional_actor_dependency = Annotated[SessionActor, Depends(get_optional_session_actor)]


@router.post("/", response_model=ManualRead, status_code=201)
def create_manual(payload: ManualCreate, db: db_dependency, actor: current_actor_dependency):
    """Crea un nuevo manual.

    Args:
        payload: Datos de creación del manual.
        db: Sesión de base de datos inyectada.

    Returns:
        ManualRead: Manual creado.
    """
    return manual_services.create_manual(db, actor, payload)


@router.get("/", response_model=list[ManualRead])
def list_manuals(
    db: db_dependency,
    actor: current_actor_dependency,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
):
    """Lista manuales con paginación.

    Args:
        db: Sesión de base de datos inyectada.
        skip: Número de registros a omitir.
        limit: Número máximo de registros a devolver.

    Returns:
        list[ManualRead]: Lista de manuales.
    """
    return manual_services.list_manuals(db, actor, skip, limit)


@router.get("/{manual_id}", response_model=ManualRead)
def get_manual(manual_id: int, db: db_dependency, actor: optional_actor_dependency):
    """Obtiene un manual por su identificador.

    Args:
        manual_id: Identificador del manual.
        db: Sesión de base de datos inyectada.

    Returns:
        ManualRead: Manual encontrado.
    """
    return manual_services.get_manual_accessible(db, manual_id, actor)


@router.put("/{manual_id}", response_model=ManualRead)
def update_manual(
    manual_id: int,
    payload: ManualUpdate,
    db: db_dependency,
    actor: current_actor_dependency,
):
    """Actualiza un manual existente.

    Args:
        manual_id: Identificador del manual.
        payload: Datos actualizables del manual.
        db: Sesión de base de datos inyectada.

    Returns:
        ManualRead: Manual actualizado.
    """
    return manual_services.update_manual(db, actor, manual_id, payload)


@router.patch("/{manual_id}/visibility", response_model=ManualRead)
def update_manual_visibility(
    manual_id: int,
    payload: ManualVisibilityUpdate,
    db: db_dependency,
    actor: current_actor_dependency,
):
    """Cambia la visibilidad de un manual propiedad del usuario."""

    return manual_services.update_manual_visibility(db, actor, manual_id, payload)


@router.post("/{manual_id}/publish-request", response_model=ManualRead)
def request_manual_publication(
    manual_id: int,
    db: db_dependency,
    actor: current_actor_dependency,
):
    """Solicita la publicación de un manual listo en el repositorio público."""

    return manual_services.request_manual_publication(db, actor, manual_id)


@router.post("/{manual_id}/withdraw-request", response_model=ManualRead)
def request_manual_repository_withdrawal(
    manual_id: int,
    db: db_dependency,
    actor: current_actor_dependency,
):
    """Solicita retirar un manual del repositorio público."""

    return manual_services.request_manual_repository_withdrawal(db, actor, manual_id)


@router.delete("/{manual_id}", status_code=204)
def delete_manual(manual_id: int, db: db_dependency, actor: current_actor_dependency):
    """Elimina un manual por identificador.

    Args:
        manual_id: Identificador del manual.
        db: Sesión de base de datos inyectada.
    """
    manual_services.delete_manual(db, actor, manual_id)


@router.post("/{manual_id}/upload/pdf", response_model=ManualRead)
def upload_manual_pdf(
    manual_id: int,
    db: db_dependency,
    actor: current_actor_dependency,
    pdf: Annotated[UploadFile, File(...)],
):
    """Sube un PDF y lo deja listo para ser procesado manualmente.

    Args:
        manual_id: Identificador del manual.
        db: Sesión de base de datos inyectada.
        pdf: Archivo PDF recibido en multipart/form-data.

    Returns:
        ManualRead: Manual actualizado tras la subida.
    """
    return manual_services.upload_manual_pdf(db, actor, manual_id, pdf)


@router.post("/{manual_id}/upload/images", response_model=ManualRead)
def upload_manual_images(
    manual_id: int,
    db: db_dependency,
    actor: current_actor_dependency,
    images: Annotated[List[UploadFile], File(...)],
):
    """Sube imágenes y las deja listas para procesarlas manualmente.

    Args:
        manual_id: Identificador del manual.
        db: Sesión de base de datos inyectada.
        images: Lista de imágenes recibidas en multipart/form-data.

    Returns:
        ManualRead: Manual actualizado tras la subida.
    """
    return manual_services.upload_manual_images(db, actor, manual_id, images)


@router.post("/{manual_id}/process", response_model=ManualRead)
def process_manual(
    manual_id: int,
    background_tasks: BackgroundTasks,
    db: db_dependency,
    actor: current_actor_dependency,
):
    """Inicia explícitamente el pipeline OCR/RAG de un manual ya subido."""

    manual = manual_services.start_manual_processing(db, actor, manual_id)
    background_tasks.add_task(
        manual_services.dispatch_manual_processing_background,
        manual_id,
    )
    return manual
