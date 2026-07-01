"""Interfaces base para motores OCR concretos."""

from abc import ABC, abstractmethod
from pathlib import Path

from app.services.ocr.models import OCRResult


class BaseOCREngine(ABC):
    """Contrato que deben implementar los motores OCR del sistema."""

    engine_name: str

    @abstractmethod
    def extract(self, image_path: Path) -> OCRResult:
        """Extrae texto y metadatos OCR desde una imagen.

        Args:
            image_path: Ruta de imagen a procesar.

        Returns:
            OCRResult: Resultado estructurado de OCR.
        """
        raise NotImplementedError