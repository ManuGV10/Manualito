"""Implementación de motor OCR basada en PaddleOCR."""

import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from app.services.ocr.engines.base import BaseOCREngine
from app.services.ocr.models import OCRBox, OCRResult, OCRToken
from app.services.ocr.utils import compose_text_from_tokens


class PaddleOCREngine(BaseOCREngine):
    """Motor OCR que adapta la salida de PaddleOCR al modelo interno."""

    engine_name = "paddle"

    def __init__(
        self,
        lang: str = "es",
        device: str = "cpu",
        use_doc_orientation_classify: bool = False,
        use_doc_unwarping: bool = False,
        use_textline_orientation: bool = False,
    ) -> None:
        """Inicializa PaddleOCR y su configuración de inferencia.

        Args:
            lang: Idioma objetivo para OCR.
            device: Dispositivo de inferencia (`cpu`, `gpu`, etc.).
            use_doc_orientation_classify: Activa clasificación de orientación.
            use_doc_unwarping: Activa corrección de deformaciones.
            use_textline_orientation: Activa orientación por líneas.

        Raises:
            RuntimeError: Si no se puede importar la dependencia PaddleOCR.
        """
        try:
            from paddleocr import PaddleOCR
        except ImportError as exc:
            raise RuntimeError(
                "No se pudo importar PaddleOCR. Instálalo con 'pip install paddleocr'."
            ) from exc

        self.lang = lang
        self.device = device

        self._ocr = PaddleOCR(
            lang=lang,
            device=device,
            use_doc_orientation_classify=use_doc_orientation_classify,
            use_doc_unwarping=use_doc_unwarping,
            use_textline_orientation=use_textline_orientation,
        )

    def extract(self, image_path: Path) -> OCRResult:
        """Ejecuta OCR sobre una imagen y normaliza su salida.

        Args:
            image_path: Ruta de la imagen a procesar.

        Returns:
            OCRResult: Resultado OCR estructurado para el resto de la app.
        """
        start = time.perf_counter()
        pages = self._ocr.predict(str(image_path))
        elapsed_ms = (time.perf_counter() - start) * 1000

        if not pages:
            return OCRResult(
                engine=self.engine_name,
                image_path=image_path,
                text="",
                tokens=[],
                elapsed_ms=elapsed_ms,
                mean_confidence=None,
                extra={"lang": self.lang, "device": self.device},
            )

        raw = _coerce_paddle_page(pages[0])
        # Se normaliza salida porque Paddle puede variar su estructura entre versiones.

        rec_texts = list(raw.get("rec_texts", []))
        rec_scores = list(raw.get("rec_scores", []))
        rec_boxes = raw.get("rec_boxes")
        rec_polys = raw.get("rec_polys")

        tokens: list[OCRToken] = []
        confidences: list[float] = []

        for idx, raw_text in enumerate(rec_texts):
            text = (raw_text or "").strip()
            if not text:
                continue

            score = _safe_float(rec_scores[idx] if idx < len(rec_scores) else 0.0, default=0.0)
            box = _extract_box(idx, rec_boxes, rec_polys)

            confidences.append(score)
            # Se conserva caja por token para reconstrucción de layout y métricas posteriores.
            tokens.append(
                OCRToken(
                    text=text,
                    confidence=score,
                    box=box,
                )
            )

        text = compose_text_from_tokens(tokens)
        mean_confidence = sum(confidences) / len(confidences) if confidences else None

        return OCRResult(
            engine=self.engine_name,
            image_path=image_path,
            text=text,
            tokens=tokens,
            elapsed_ms=elapsed_ms,
            mean_confidence=mean_confidence,
            extra={
                "lang": self.lang,
                "device": self.device,
                "raw_keys": sorted(raw.keys()),
            },
        )


def _coerce_paddle_page(page: Any) -> dict[str, Any]:
    """Convierte un resultado de PaddleOCR a un diccionario uniforme.

    Args:
        page: Objeto de salida de PaddleOCR (distintas variantes).

    Returns:
        dict[str, Any]: Página OCR normalizada.

    Raises:
        TypeError: Si no puede interpretarse el formato de salida.
    """
    candidate: Any = page

    if isinstance(candidate, dict):
        return candidate.get("res", candidate)

    if hasattr(candidate, "res"):
        raw = getattr(candidate, "res")
        if isinstance(raw, dict):
            return raw

    if hasattr(candidate, "to_dict"):
        raw = candidate.to_dict()
        if isinstance(raw, dict):
            return raw.get("res", raw)

    if hasattr(candidate, "json"):
        # Algunos objetos exponen serialización JSON en lugar de dict directo.
        raw_json = candidate.json() if callable(candidate.json) else candidate.json
        if isinstance(raw_json, str):
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict):
                return parsed.get("res", parsed)

    raise TypeError(f"No se pudo interpretar el resultado de PaddleOCR: {type(page)!r}")


def _extract_box(
    idx: int,
    rec_boxes: Any,
    rec_polys: Any,
) -> OCRBox | None:
    """Extrae una caja delimitadora desde formatos `rec_boxes` o `rec_polys`.

    Args:
        idx: Índice del token actual.
        rec_boxes: Cajas rectangulares devueltas por PaddleOCR.
        rec_polys: Polígonos devueltos por PaddleOCR.

    Returns:
        OCRBox | None: Caja normalizada o `None` si no hay datos válidos.
    """
    if rec_boxes is not None:
        try:
            # Formato caja [x_min, y_min, x_max, y_max].
            box = np.asarray(rec_boxes[idx]).astype(int).tolist()
            if len(box) == 4:
                return OCRBox(
                    x_min=int(box[0]),
                    y_min=int(box[1]),
                    x_max=int(box[2]),
                    y_max=int(box[3]),
                )
        except Exception:
            pass

    if rec_polys is not None:
        try:
            # Si viene polígono, se proyecta a bounding box para unificar consumo.
            poly = np.asarray(rec_polys[idx]).astype(int)
            xs = poly[:, 0]
            ys = poly[:, 1]
            return OCRBox(
                x_min=int(xs.min()),
                y_min=int(ys.min()),
                x_max=int(xs.max()),
                y_max=int(ys.max()),
            )
        except Exception:
            pass

    return None


def _safe_float(value: object, default: float = 0.0) -> float:
    """Convierte un valor a `float` con fallback seguro.

    Args:
        value: Valor de entrada.
        default: Valor de retorno en caso de conversión fallida.

    Returns:
        float: Valor convertido o `default`.
    """
    try:
        return float(value)
    except (TypeError, ValueError):
        return default