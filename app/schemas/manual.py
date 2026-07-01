"""Esquemas Pydantic para recursos de manuales."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict

from app.models.manual import ManualRagStatus, ManualStatus, ManualVisibility


class ManualCreate(BaseModel):
    """Payload requerido para crear un manual.

    Attributes:
        title: Título descriptivo del manual.
    """

    title: str


class ManualUpdate(BaseModel):
    """Payload permitido para actualizar un manual.

    Attributes:
        title: Nuevo título del manual si se desea cambiar.
    """

    title: str


class ManualRead(BaseModel):
    """Representación pública de un manual en respuestas de API.

    Attributes:
        id: Identificador interno del manual.
        title: Título del manual.
        status: Estado del flujo de procesamiento.
        storage_path: Ruta base de almacenamiento del manual.
        error_message: Mensaje de error cuando el procesamiento falla.
        total_pages: Número total de páginas detectadas.
        processed_pages: Número de páginas procesadas hasta el momento.
        created_at: Fecha de creación del registro.
        updated_at: Fecha de última actualización del registro.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int | None = None
    guest_session_id: int | None = None
    title: str
    language: str | None = None
    status: ManualStatus
    rag_status: ManualRagStatus
    visibility: ManualVisibility

    storage_path: Optional[str] = None
    error_message: Optional[str] = None
    rag_error_message: Optional[str] = None

    total_pages: Optional[int] = None
    processed_pages: Optional[int] = None

    created_at: datetime
    updated_at: datetime


class ManualVisibilityUpdate(BaseModel):
    """Payload para cambiar la visibilidad de un manual."""

    visibility: Literal[ManualVisibility.PRIVATE, ManualVisibility.PUBLIC]
