"""Funciones de limpieza y normalización de texto OCR/PDF."""

import re
import unicodedata


def clean_native_pdf_text(text: str) -> str:
    """Limpia texto extraído de PDFs nativos.

    Args:
        text: Texto bruto extraído directamente del PDF.

    Returns:
        str: Texto normalizado y con formato consistente.
    """
    text = normalize_unicode_and_whitespace(text)
    text = join_hyphenated_line_breaks(text)
    text = normalize_line_breaks(text)
    text = normalize_bullets(text)
    text = collapse_inner_spaces_preserving_newlines(text)
    return text


def clean_ocr_text(text: str) -> str:
    """Limpia texto OCR aplicando reglas generales y específicas de ruido.

    Args:
        text: Texto bruto devuelto por motor OCR.

    Returns:
        str: Texto limpiado para almacenamiento y consulta.
    """
    text = normalize_unicode_and_whitespace(text)
    text = join_hyphenated_line_breaks(text)
    text = normalize_line_breaks(text)
    text = normalize_bullets(text)
    text = collapse_inner_spaces_preserving_newlines(text)

    text = _normalize_ocr_punctuation_spacing(text)
    text = _remove_noisy_empty_lines(text)
    text = _remove_isolated_noise_symbols(text)
    return text


def normalize_unicode_and_whitespace(text: str) -> str:
    """Normaliza Unicode y espacios para un tratamiento homogéneo.

    Args:
        text: Texto de entrada.

    Returns:
        str: Texto con saltos y espacios normalizados.
    """
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\u00A0", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\t", " ")
    return text


def join_hyphenated_line_breaks(text: str) -> str:
    """Une palabras partidas por guión al final de línea.

    Args:
        text: Texto de entrada.

    Returns:
        str: Texto con cortes silábicos reparados.
    """
    return re.sub(r"([A-Za-zÁÉÍÓÚÜÑáéíóúüñ])-\n([A-Za-zÁÉÍÓÚÜÑáéíóúüñ])", r"\1\2", text)


def normalize_line_breaks(text: str) -> str:
    """Normaliza saltos de línea y recorta espacios de final de línea.

    Args:
        text: Texto de entrada.

    Returns:
        str: Texto con estructura de párrafos estabilizada.
    """
    text = re.sub(r"[ \t]+(\n|$)", r"\1", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def normalize_bullets(text: str) -> str:
    """Convierte viñetas Unicode frecuentes a formato estándar con guion.

    Args:
        text: Texto de entrada.

    Returns:
        str: Texto con viñetas normalizadas.
    """
    bullet_chars = ["•", "◦", "·", "▪", "‣", "●"]

    for bullet in bullet_chars:
        text = text.replace(f"{bullet} ", "- ")
        text = text.replace(bullet, "-")

    return text


def collapse_inner_spaces_preserving_newlines(text: str) -> str:
    """Reduce espacios repetidos sin perder estructura de líneas.

    Args:
        text: Texto de entrada.

    Returns:
        str: Texto con espacios internos colapsados.
    """
    cleaned_lines: list[str] = []
    for line in text.split("\n"):
        cleaned_lines.append(re.sub(r"[ ]{2,}", " ", line))

    return "\n".join(cleaned_lines)


def _normalize_ocr_punctuation_spacing(text: str) -> str:
    """Ajusta espacios alrededor de signos de puntuación en texto OCR.

    Args:
        text: Texto OCR de entrada.

    Returns:
        str: Texto con espaciado de puntuación consistente.
    """
    text = text.replace("...", "__ELLIPSIS__")
    text = text.replace("…", "__ELLIPSIS__")

    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"([,;:!?])([^\s])", r"\1 \2", text)
    text = re.sub(r"(?<!\.)\.(?![.\s])", ". ", text)

    text = text.replace("__ELLIPSIS__", "...")
    return text


def _remove_noisy_empty_lines(text: str) -> str:
    """Elimina líneas con ruido no informativo típico de OCR.

    Args:
        text: Texto OCR de entrada.

    Returns:
        str: Texto sin líneas de ruido aislado.
    """
    cleaned_lines: list[str] = []

    for line in text.split("\n"):
        stripped = line.strip()

        if not stripped:
            cleaned_lines.append("")
            continue

        if len(stripped) <= 2 and not any(char.isalnum() for char in stripped):
            continue

        cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def _remove_isolated_noise_symbols(text: str) -> str:
    """Elimina secuencias de símbolos que suelen ser artefactos OCR.

    Args:
        text: Texto OCR de entrada.

    Returns:
        str: Texto con artefactos simbólicos reducidos.
    """
    text = re.sub(r"[|*_~]{2,}", "", text)
    text = re.sub(r"^[^\w\s]{2,}$", "", text, flags=re.MULTILINE)
    return text
