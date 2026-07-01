"""Modelos de datos para resultados OCR."""

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class OCRBox:
    """Caja delimitadora de un fragmento de texto OCR.

    Attributes:
        x_min: Coordenada X mínima.
        y_min: Coordenada Y mínima.
        x_max: Coordenada X máxima.
        y_max: Coordenada Y máxima.
    """

    x_min: int
    y_min: int
    x_max: int
    y_max: int


@dataclass(frozen=True)
class OCRToken:
    """Token textual detectado por OCR.

    Attributes:
        text: Texto reconocido.
        confidence: Confianza del motor en rango aproximado 0..1.
        box: Caja delimitadora opcional del token.
    """

    text: str
    confidence: float
    box: OCRBox | None = None


@dataclass(frozen=True)
class OCRResult:
    """Resultado completo de una ejecución OCR.

    Attributes:
        engine: Nombre del motor OCR utilizado.
        image_path: Ruta de imagen procesada.
        text: Texto compuesto final.
        tokens: Tokens detectados por OCR.
        elapsed_ms: Duración total de inferencia en milisegundos.
        mean_confidence: Confianza media global cuando está disponible.
        extra: Metadatos adicionales dependientes del motor.
    """

    engine: str
    image_path: Path
    text: str
    tokens: list[OCRToken]
    elapsed_ms: float
    mean_confidence: float | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serializa el resultado OCR a diccionario JSON-friendly.

        Returns:
            dict[str, Any]: Resultado OCR serializable.
        """
        data = asdict(self)
        data["image_path"] = str(self.image_path)
        return data
