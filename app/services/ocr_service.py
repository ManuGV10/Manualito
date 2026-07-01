"""Servicio de alto nivel para extracción OCR."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.services.ocr.engines.base import BaseOCREngine
from app.services.ocr.engines.paddle_engine import PaddleOCREngine
from app.services.ocr.models import OCRResult


@dataclass(frozen=True)
class OCRServiceConfig:
    """
    Configuración del servicio OCR de aplicación.
    Está preparada para que en el futuro se puedan volver a añadir
    más motores, aunque ahora el flujo normal use Paddle.
    """
    engine_name: str = "paddle"
    lang: str = "es"
    device: str = "cpu"
    use_doc_orientation_classify: bool = False
    use_doc_unwarping: bool = False
    use_textline_orientation: bool = False


class OCRService:
    """
    Servicio de alto nivel para ejecutar OCR sobre una imagen.

    Responsabilidades:
    - Construir el motor OCR adecuado a partir de una configuración.
    - Exponer una API estable al resto de la aplicación.
    - Devolver siempre OCRResult, independientemente del motor usado.
    """

    def __init__(self, config: OCRServiceConfig | None = None) -> None:
        """Inicializa el servicio OCR.

        Args:
            config: Configuración opcional del motor OCR.
        """
        self.config = config or OCRServiceConfig()
        self.engine = self._build_engine(self.config)

    @staticmethod
    def _build_engine(config: OCRServiceConfig) -> BaseOCREngine:
        """Construye una implementación de motor OCR según configuración.

        Args:
            config: Configuración de motor OCR.

        Returns:
            BaseOCREngine: Instancia de motor inicializada.

        Raises:
            ValueError: Si el nombre de motor no está soportado.
        """
        engine_name = config.engine_name.strip().lower()

        if engine_name == "paddle":
            return PaddleOCREngine(
                lang=config.lang,
                device=config.device,
                use_doc_orientation_classify=config.use_doc_orientation_classify,
                use_doc_unwarping=config.use_doc_unwarping,
                use_textline_orientation=config.use_textline_orientation,
            )

        raise ValueError(
            f"Motor OCR no soportado: {config.engine_name!r}. "
            "Motores soportados actualmente: 'paddle'."
        )

    def extract(self, image_path: str | Path) -> OCRResult:
        """
        Ejecuta OCR y devuelve el resultado estructurado.

        Args:
            image_path: Ruta de imagen de entrada.

        Returns:
            OCRResult: Resultado OCR estructurado.

        Raises:
            FileNotFoundError: Si la ruta no existe.
            ValueError: Si la ruta no apunta a un archivo.
        """
        path = Path(image_path)

        if not path.exists():
            raise FileNotFoundError(f"No existe la imagen: {path}")

        if not path.is_file():
            raise ValueError(f"La ruta no apunta a un archivo de imagen: {path}")

        return self.engine.extract(path)

    def extract_text(self, image_path: str | Path) -> str:
        """
        Atajo útil cuando solo interesa el texto plano.

        Args:
            image_path: Ruta de imagen de entrada.

        Returns:
            str: Texto OCR extraído.
        """
        result = self.extract(image_path)
        return result.text


@lru_cache(maxsize=2)
def get_ocr_service(
    engine_name: str = "paddle",
    lang: str = "es",
    device: str = "cpu",
    use_doc_orientation_classify: bool = False,
    use_doc_unwarping: bool = False,
    use_textline_orientation: bool = False,
) -> OCRService:
    """
    Devuelve una instancia cacheada del servicio OCR.

    Esto evita reinicializar PaddleOCR continuamente, que es caro.

    Args:
        engine_name: Nombre lógico del motor OCR.
        lang: Idioma objetivo para reconocimiento.
        device: Dispositivo de inferencia (`cpu`, `gpu`, etc.).
        use_doc_orientation_classify: Activa clasificación de orientación.
        use_doc_unwarping: Activa corrección de deformación.
        use_textline_orientation: Activa orientación por línea de texto.

    Returns:
        OCRService: Servicio OCR inicializado y cacheado.
    """
    config = OCRServiceConfig(
        engine_name=engine_name,
        lang=lang,
        device=device,
        use_doc_orientation_classify=use_doc_orientation_classify,
        use_doc_unwarping=use_doc_unwarping,
        use_textline_orientation=use_textline_orientation,
    )
    return OCRService(config)


def run_ocr(
    image_path: str | Path,
    *,
    engine_name: str = "paddle",
    lang: str = "es",
    device: str = "cpu",
    use_doc_orientation_classify: bool = False,
    use_doc_unwarping: bool = False,
    use_textline_orientation: bool = False,
    service: OCRService | None = None,
) -> OCRResult:
    """
    Función de conveniencia para el resto de servicios.

    Uso típico:
        result = run_ocr(image_path)

    Args:
        image_path: Ruta de imagen a procesar.
        engine_name: Nombre del motor OCR.
        lang: Idioma objetivo para OCR.
        device: Dispositivo de inferencia.
        use_doc_orientation_classify: Activa clasificación de orientación.
        use_doc_unwarping: Activa corrección de deformación de documento.
        use_textline_orientation: Activa orientación por línea.
        service: Instancia opcional preconstruida de `OCRService`.

    Returns:
        OCRResult: Resultado OCR estructurado.
    """
    ocr_service = service or get_ocr_service(
        engine_name=engine_name,
        lang=lang,
        device=device,
        use_doc_orientation_classify=use_doc_orientation_classify,
        use_doc_unwarping=use_doc_unwarping,
        use_textline_orientation=use_textline_orientation,
    )
    return ocr_service.extract(image_path)


def extract_text(
    image_path: str | Path,
    *,
    engine_name: str = "paddle",
    lang: str = "es",
    device: str = "cpu",
    use_doc_orientation_classify: bool = False,
    use_doc_unwarping: bool = False,
    use_textline_orientation: bool = False,
    service: OCRService | None = None,
) -> str:
    """
    Variante de conveniencia cuando solo necesitas el texto OCR.

    Args:
        image_path: Ruta de imagen a procesar.
        engine_name: Nombre del motor OCR.
        lang: Idioma objetivo para OCR.
        device: Dispositivo de inferencia.
        use_doc_orientation_classify: Activa clasificación de orientación.
        use_doc_unwarping: Activa corrección de deformación de documento.
        use_textline_orientation: Activa orientación por línea.
        service: Instancia opcional preconstruida de `OCRService`.

    Returns:
        str: Texto OCR resultante.
    """
    result = run_ocr(
        image_path=image_path,
        engine_name=engine_name,
        lang=lang,
        device=device,
        use_doc_orientation_classify=use_doc_orientation_classify,
        use_doc_unwarping=use_doc_unwarping,
        use_textline_orientation=use_textline_orientation,
        service=service,
    )
    return result.text