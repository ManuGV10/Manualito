"""Utilidades para detección de tipo de PDF y extracción/renderizado."""

from dataclasses import dataclass
from pathlib import Path
import re

import fitz

MIN_CHARS_PER_PAGE = 80
MIN_ALPHA_RATIO = 0.55

@dataclass(frozen=True)
class PdfPageAnalysis:
    """Análisis detallado de una página PDF para detección de texto nativo.
    
     Attributes:
        page_number: Número de la página analizada.
        has_native_text: `True` si la página contiene texto nativo.
        text: Texto extraído de la página.
        reason: Explicación de la clasificación de la página.
    """

    page_number: int
    has_native_text: bool
    text: str
    reason: str

def get_pdf_page_count(pdf_path: Path) -> int:
    """Obtiene el número total de páginas de un PDF.
    
     Args:
        pdf_path: Ruta al archivo PDF.
        
     Returns:
        Número total de páginas.
    """

    doc = fitz.open(pdf_path)
    try:
        return doc.page_count
    finally:
        doc.close()


def analyze_pdf_pages(pdf_path: Path) -> list[PdfPageAnalysis]:
    """Analiza cada página de un PDF para detectar presencia de texto nativo.
    
     Args:
        pdf_path: Ruta al archivo PDF.
        
    Returns:
        Lista de análisis por página con texto detectado y razones.
    """
    doc = fitz.open(pdf_path)
    try:
        analyses: list[PdfPageAnalysis] = []

        for idx in range(doc.page_count):
            page = doc.load_page(idx)
            text = (page.get_text() or "").strip()

            valid = _looks_like_valid_text(text)
            reason = "native_text_ok" if valid else "native_text_poor"

            analyses.append(
                PdfPageAnalysis(
                    page_number=idx + 1,
                    has_native_text=valid,
                    text=text,
                    reason=reason,
                )
            )

        return analyses
    finally:
        doc.close()


def render_page_to_images(
    pdf_path: Path,
    output_path: Path,
    page_number: int,
    dpi: int = 300,
    filename_template: str = "page_{page_num:03d}.png",
) -> Path:
    """Renderiza un PDF a imágenes rasterizadas por página.

    Args:
        pdf_path: Ruta al archivo PDF.
        output_path: Ruta destino para la imagen generada.
        dpi: Resolución de salida.
        page_number: Número de la página a renderizar.
        filename_template: Plantilla de nombre por página.

    Returns:
        Path: Ruta de la imagen generada.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_path)
    try:
        page = doc.load_page(page_number - 1)

        # PDF trabaja en base 72 DPI; se escala a la resolución deseada para OCR.
        zoom = dpi / 72
        matrix = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        pix.save(output_path)
        return output_path
    finally:
        doc.close()


def _looks_like_valid_text(text: str) -> bool:
    """Evalúa si un texto tiene señales de ser contenido legible real.

    Args:
        text: Texto candidato extraído de una página PDF.

    Returns:
        bool: `True` si cumple heurísticas mínimas de texto válido.
    """
    if not text:
        return False
    if len(text) < MIN_CHARS_PER_PAGE:
        return False

    alpha = sum(ch.isalpha() for ch in text)
    total = max(len(text), 1)
    # Filtra páginas con extracción ruidosa (símbolos, números aislados, etc.).
    if (alpha / total) < MIN_ALPHA_RATIO:
        return False

    if not re.search(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{3,}", text):
        return False

    return True
