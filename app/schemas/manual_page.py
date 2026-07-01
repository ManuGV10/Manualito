"""Esquemas Pydantic para páginas de manuales."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ManualPageRead(BaseModel):
    """Representación pública de una página de manual.

    Attributes:
        id: Identificador interno de la página.
        manual_id: Identificador del manual al que pertenece.
        page_number: Número de página dentro del manual.
        image_path: Ruta de la imagen original/derivada.
        ocr_text: Texto crudo extraído por OCR.
        clean_text: Texto limpiado para consumo posterior.
        created_at: Fecha de creación del registro.
        updated_at: Fecha de última actualización del registro.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    manual_id: int
    page_number: int
    image_path: Optional[str] = None
    ocr_text: Optional[str] = None
    clean_text: Optional[str] = None
    created_at: datetime
    updated_at: datetime

