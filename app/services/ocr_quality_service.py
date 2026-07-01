"""Evaluación heurística de calidad para resultados OCR."""

from __future__ import annotations

from dataclasses import dataclass, field
import re

from app.services.ocr.models import OCRResult


@dataclass(frozen=True)
class OCRQualityThresholds:
    """
    Umbrales ajustables para decidir si un resultado OCR parece usable
    o si merece la pena reintentar con un preprocesado más avanzado.
    """
    min_char_count: int = 60
    min_token_count: int = 8
    min_mean_confidence: float = 0.85
    max_weird_char_ratio: float = 0.08


@dataclass(frozen=True)
class OCRQualityReport:
    """
    Resultado de la evaluación de calidad OCR.
    """
    is_good: bool
    should_retry: bool
    score: float
    reasons: list[str] = field(default_factory=list)

    char_count: int = 0
    token_count: int = 0
    mean_confidence: float | None = None
    weird_char_ratio: float = 0.0


def evaluate_ocr_quality(
    result: OCRResult,
    thresholds: OCRQualityThresholds | None = None,
) -> OCRQualityReport:
    """
    Evalúa si el OCR parece bueno o malo usando señales sencillas:
    - cantidad de texto extraído
    - número de tokens útiles
    - confianza media del motor
    - proporción de caracteres raros

    Args:
        result: Resultado OCR a evaluar.
        thresholds: Umbrales opcionales de calidad.

    Returns:
        OCRQualityReport: Informe con diagnóstico y score global.
    """
    thresholds = thresholds or OCRQualityThresholds()

    text = (result.text or "").strip()
    char_count = len(text)

    token_count = sum(1 for token in result.tokens if token.text and token.text.strip())
    mean_confidence = result.mean_confidence
    # Ratio alto suele indicar OCR con basura (glifos raros, ruido o artefactos).
    weird_char_ratio = _compute_weird_char_ratio(text)

    reasons: list[str] = []
    is_good = True

    if char_count < thresholds.min_char_count:
        is_good = False
        reasons.append("too_few_chars")

    if token_count < thresholds.min_token_count:
        is_good = False
        reasons.append("too_few_tokens")

    if mean_confidence is not None and mean_confidence < thresholds.min_mean_confidence:
        is_good = False
        reasons.append("low_mean_confidence")

    if weird_char_ratio > thresholds.max_weird_char_ratio:
        is_good = False
        reasons.append("too_many_weird_chars")

    score = _compute_quality_score(
        char_count=char_count,
        token_count=token_count,
        mean_confidence=mean_confidence,
        weird_char_ratio=weird_char_ratio,
        thresholds=thresholds,
    )

    return OCRQualityReport(
        is_good=is_good,
        should_retry=not is_good,
        score=score,
        reasons=reasons,
        char_count=char_count,
        token_count=token_count,
        mean_confidence=mean_confidence,
        weird_char_ratio=weird_char_ratio,
    )


def should_retry_with_advanced_preprocessing(report: OCRQualityReport) -> bool:
    """
    Función de conveniencia para el pipeline:
    si devuelve True, merece la pena relanzar OCR con un preprocesado mejor.

    Args:
        report: Informe de calidad OCR.

    Returns:
        bool: `True` cuando se recomienda reintentar.
    """
    return report.should_retry


def choose_best_ocr_result(
    primary_result: OCRResult,
    primary_report: OCRQualityReport,
    secondary_result: OCRResult | None,
    secondary_report: OCRQualityReport | None,
) -> OCRResult:
    """
    Elige el mejor OCR entre dos candidatos.
    Pensado para comparar:
    - OCR con preprocesado básico
    - OCR con preprocesado avanzado

    Args:
        primary_result: Resultado principal (normalmente preprocesado básico).
        primary_report: Informe de calidad del resultado principal.
        secondary_result: Resultado alternativo (normalmente avanzado).
        secondary_report: Informe de calidad del resultado alternativo.

    Returns:
        OCRResult: Resultado seleccionado como mejor candidato.
    """
    if secondary_result is None or secondary_report is None:
        return primary_result

    # 1) Prioridad al score global
    if secondary_report.score > primary_report.score:
        return secondary_result
    if primary_report.score > secondary_report.score:
        return primary_result

    # 2) Si empatan, priorizamos confianza media si ambos la tienen
    if (
        primary_report.mean_confidence is not None
        and secondary_report.mean_confidence is not None
    ):
        if secondary_report.mean_confidence > primary_report.mean_confidence:
            return secondary_result
        if primary_report.mean_confidence > secondary_report.mean_confidence:
            return primary_result

    # 3) Si sigue empatado, priorizamos más texto útil
    if secondary_report.char_count > primary_report.char_count:
        return secondary_result

    return primary_result


def _compute_weird_char_ratio(text: str) -> float:
    """
    Penaliza símbolos extraños o basura OCR.
    El patrón permitido es bastante permisivo para español.

    Args:
        text: Texto OCR de entrada.

    Returns:
        float: Proporción de caracteres no permitidos.
    """
    if not text:
        # Sin texto útil, se considera la peor señal posible.
        return 1.0

    allowed_pattern = re.compile(
        r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9\s\.,;:¿\?!¡!\-_/\\(){}\[\]\"'%&+=<>*@#€$]"
    )

    weird_count = sum(1 for ch in text if not allowed_pattern.fullmatch(ch))
    return weird_count / max(len(text), 1)


def _compute_quality_score(
    *,
    char_count: int,
    token_count: int,
    mean_confidence: float | None,
    weird_char_ratio: float,
    thresholds: OCRQualityThresholds,
) -> float:
    """
    Score 0..1 aproximado para comparar resultados OCR entre sí.
    No pretende ser una métrica científica; sirve para selección interna.

    Args:
        char_count: Número de caracteres útiles detectados.
        token_count: Número de tokens no vacíos.
        mean_confidence: Confianza media del motor si está disponible.
        weird_char_ratio: Proporción de caracteres extraños.
        thresholds: Umbrales de referencia para normalización.

    Returns:
        float: Score normalizado en el rango 0..1.
    """
    char_score = min(char_count / max(thresholds.min_char_count, 1), 1.0)
    token_score = min(token_count / max(thresholds.min_token_count, 1), 1.0)

    if mean_confidence is None:
        confidence_score = 0.5
    else:
        confidence_score = max(0.0, min(mean_confidence, 1.0))

    weird_penalty = max(0.0, min(weird_char_ratio / max(thresholds.max_weird_char_ratio, 1e-6), 1.0))

    # Pesos razonables en mi opinión para este caso:
    # - confianza media importa bastante
    # - cantidad de texto importa
    # - rarezas penalizan
    score = (
        0.40 * confidence_score
        + 0.25 * char_score
        + 0.20 * token_score
        + 0.15 * (1.0 - weird_penalty)
    )

    return max(0.0, min(score, 1.0))