"""Utilidades para evaluación y composición de resultados OCR."""

from collections.abc import Sequence
import re
import statistics
import unicodedata

from app.services.ocr.models import OCRToken


def normalize_for_comparison(text: str) -> str:
    """Normaliza texto para comparaciones robustas.

    Args:
        text: Texto de entrada.

    Returns:
        str: Texto normalizado en minúsculas y con espacios colapsados.
    """
    text = unicodedata.normalize("NFC", text)
    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _levenshtein_distance(seq_a: Sequence, seq_b: Sequence) -> int:
    """Calcula distancia de Levenshtein entre dos secuencias.

    Args:
        seq_a: Secuencia de referencia.
        seq_b: Secuencia de predicción.

    Returns:
        int: Número mínimo de operaciones de edición.
    """
    if seq_a == seq_b:
        return 0
    if len(seq_a) == 0:
        return len(seq_b)
    if len(seq_b) == 0:
        return len(seq_a)

    # Implementación iterativa con memoria O(n) sobre la secuencia menor.
    previous = list(range(len(seq_b) + 1))
    for i, a in enumerate(seq_a, start=1):
        current = [i]
        for j, b in enumerate(seq_b, start=1):
            insert_cost = current[j - 1] + 1
            delete_cost = previous[j] + 1
            replace_cost = previous[j - 1] + (0 if a == b else 1)
            current.append(min(insert_cost, delete_cost, replace_cost))
        previous = current

    return previous[-1]


def char_error_rate(reference: str, prediction: str) -> float | None:
    """Calcula CER entre texto de referencia y predicción.

    Args:
        reference: Texto esperado.
        prediction: Texto predicho.

    Returns:
        float | None: CER en rango 0..n o `None` cuando no hay referencia.
    """
    ref = normalize_for_comparison(reference)
    pred = normalize_for_comparison(prediction)

    if not ref and not pred:
        return 0.0
    if not ref:
        return None

    dist = _levenshtein_distance(ref, pred)
    return dist / max(len(ref), 1)


def word_error_rate(reference: str, prediction: str) -> float | None:
    """Calcula WER entre texto de referencia y predicción.

    Args:
        reference: Texto esperado.
        prediction: Texto predicho.

    Returns:
        float | None: WER en rango 0..n o `None` cuando no hay referencia.
    """
    ref_words = normalize_for_comparison(reference).split()
    pred_words = normalize_for_comparison(prediction).split()

    if not ref_words and not pred_words:
        return 0.0
    if not ref_words:
        return None

    dist = _levenshtein_distance(ref_words, pred_words)
    return dist / max(len(ref_words), 1)


def compose_text_from_tokens(tokens: list[OCRToken]) -> str:
    """Reconstruye texto multilinea a partir de tokens OCR y sus cajas.

    Args:
        tokens: Lista de tokens OCR detectados.

    Returns:
        str: Texto compuesto ordenado por líneas y posición horizontal.
    """
    if not tokens:
        return ""

    if any(token.box is None for token in tokens):
        # Fallback para motores sin coordenadas: no se puede reconstruir layout.
        return " ".join(token.text for token in tokens if token.text.strip()).strip()

    heights = [
        max(1, token.box.y_max - token.box.y_min)
        for token in tokens
        if token.box is not None
    ]
    median_height = statistics.median(heights) if heights else 20
    line_tolerance = max(10, int(median_height * 0.6))
    # Tolerancia dinámica: evita romper una misma línea por pequeñas variaciones de OCR.

    def y_center(token: OCRToken) -> float:
        assert token.box is not None
        return (token.box.y_min + token.box.y_max) / 2

    ordered = sorted(
        tokens,
        key=lambda token: (y_center(token), token.box.x_min if token.box else 0),
    )

    lines: list[list[OCRToken]] = []
    current_line: list[OCRToken] = []
    current_y: float | None = None

    for token in ordered:
        yc = y_center(token)

        if current_y is None:
            current_line = [token]
            current_y = yc
            continue

        if abs(yc - current_y) <= line_tolerance:
            current_line.append(token)
            current_y = (current_y + yc) / 2
        else:
            lines.append(current_line)
            current_line = [token]
            current_y = yc

    if current_line:
        lines.append(current_line)

    rendered_lines: list[str] = []
    for line in lines:
        line_sorted = sorted(line, key=lambda token: token.box.x_min if token.box else 0)
        rendered = " ".join(token.text for token in line_sorted if token.text.strip()).strip()
        if rendered:
            rendered_lines.append(rendered)

    return "\n".join(rendered_lines)
