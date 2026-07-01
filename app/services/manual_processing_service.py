"""Pipeline de procesamiento de manuales (PDF e imágenes) con OCR."""

from pathlib import Path

from langdetect import LangDetectException, detect
from sqlalchemy.orm import Session

from app.core.config import settings
from app.services import (
    image_processing_service,
    manual_pages_service,
    manual_repo,
    ocr_quality_service,
    ocr_service,
    pdf_service,
    text_cleaning_service,
)
from app.services.storage_service import StorageService


def _detect_language(texts: list[str]) -> str | None:
    """Detecta el idioma predominante a partir de fragmentos de texto.

    Args:
        texts: Lista de fragmentos textuales obtenidos durante procesamiento.

    Returns:
        str | None: Código de idioma detectado o `None` si no hay muestra útil.
    """
    sample = " ".join(text.strip() for text in texts if text).strip()

    if len(sample) < 30:
        return None

    try:
        return detect(sample[:4000])
    except LangDetectException:
        return None


def process_pdf(db: Session, manual_id: int, pdf_path: Path) -> dict:
    """Procesa un PDF detectando si es digital o escaneado.

    Para PDFs digitales extrae texto nativo. Para PDFs escaneados renderiza
    páginas a imágenes y ejecuta OCR con preprocesado adaptativo.

    Args:
        db: Sesión activa de SQLAlchemy.
        manual_id: Identificador del manual.
        pdf_path: Ruta al PDF almacenado.

    Returns:
        dict: Resumen con páginas e idioma detectado.
    """
    manual = manual_repo.get_by_id(db, manual_id)
    page_analyses = pdf_service.analyze_pdf_pages(pdf_path)
    storage = StorageService(settings.STORAGE_DIR)
    pages_dir = storage.get_pages_dir(manual_id)
    cover_path = storage.get_cover_path(manual_id)

    detected_texts: list[str] = []

    manual.total_pages = len(page_analyses)
    manual.processed_pages = 0
    db.commit()

    if page_analyses:
        pdf_service.render_page_to_images(
            pdf_path=pdf_path,
            output_path=cover_path,
            page_number=1,
            dpi=144,
        )

    for analysis in page_analyses:
        page_number = analysis.page_number

        if analysis.has_native_text:
            clean_text = text_cleaning_service.clean_native_pdf_text(analysis.text)
            manual_pages_service.create_or_update_manual_page(
                db,
                manual_id,
                page_number,
                ocr_text=None,
                clean_text=clean_text,
                image_path=None,
            )
            detected_texts.append(clean_text)
        else:
            image_path = pages_dir / f"page_{page_number:03d}.png"
            pdf_service.render_page_to_images(
                pdf_path=pdf_path,
                output_path=image_path,
                page_number=page_number,
            )

            ocr_result, _used_processed_path, _used_preprocess_level = process_image_with_ocr(
                image_path=image_path,
                manual_id=manual_id,
            )

            clean_text = text_cleaning_service.clean_ocr_text(ocr_result.text or "")
            manual_pages_service.create_or_update_manual_page(
                db,
                manual_id,
                page_number,
                ocr_text=ocr_result.text,
                clean_text=clean_text,
                image_path=str(image_path),
            )
            detected_texts.append(clean_text or ocr_result.text or "")

        manual.processed_pages = page_number
        db.commit()
    
    manual.language = _detect_language(detected_texts)
    db.commit()

    native_pages = sum(1 for item in page_analyses if item.has_native_text)
    ocr_pages = len(page_analyses) - native_pages

    return {
        "manual_id": manual_id,
        "pages": len(page_analyses),
        "native_pages": native_pages,
        "ocr_pages": ocr_pages,
        "language": manual.language,
    }


def process_images(db: Session, image_paths: list[Path], manual_id: int) -> dict:
    """Procesa un conjunto de imágenes subidas directamente por el usuario.

    Args:
        db: Sesión activa de SQLAlchemy.
        image_paths: Rutas de imágenes ordenadas por página.
        manual_id: Identificador del manual.

    Returns:
        dict: Resumen de procesamiento e idioma detectado.
    """
    manual = manual_repo.get_by_id(db, manual_id)
    storage = StorageService(settings.STORAGE_DIR)
    detected_texts: list[str] = []

    manual.total_pages = len(image_paths)
    manual.processed_pages = 0
    db.commit()

    if image_paths:
        storage.create_cover_from_image(image_paths[0], manual_id)

    for idx, image_path in enumerate(image_paths, start=1):
        ocr_result, _used_processed_path, _used_preprocess_level = process_image_with_ocr(
            image_path=image_path,
            manual_id=manual_id,
        )

        clean_text = text_cleaning_service.clean_ocr_text(ocr_result.text or "")
        manual_pages_service.create_or_update_manual_page(
            db,
            manual_id,
            idx,
            ocr_text=ocr_result.text,
            clean_text=clean_text,
            image_path=str(image_path),
        )

        detected_texts.append(clean_text or ocr_result.text or "")
        manual.processed_pages = idx
        db.commit()

    manual.language = _detect_language(detected_texts)
    db.commit()

    return {
        "manual_id": manual_id,
        "mode": "uploaded_images",
        "pages": len(image_paths),
        "language": manual.language,
    }


def process_image_with_ocr(image_path: Path, manual_id: int):
    """Ejecuta OCR con selección adaptativa entre preprocesado básico/avanzado.

    Args:
        image_path: Ruta de imagen a procesar.
        manual_id: Identificador del manual, usado para rutas de salida.

    Returns:
        tuple: `(ocr_result, processed_image_path, preprocess_level)`.
    """
    storage = StorageService(settings.STORAGE_DIR)
    processed_dir = storage.get_processed_dir(manual_id)

    basic_output_path = processed_dir / f"{image_path.stem}_basic{image_path.suffix}"
    advanced_output_path = processed_dir / f"{image_path.stem}_advanced{image_path.suffix}"

    metrics = image_processing_service.analyze_image_quality(image_path)
    # Esta bandera evita confiar en OCR básico cuando la imagen ya nace degradada.
    force_advanced = image_processing_service.needs_advanced_processing(metrics)

    basic_processed_path = image_processing_service.preprocess_image_basic(
        image_path,
        basic_output_path,
    )
    basic_ocr_result = ocr_service.run_ocr(basic_processed_path)
    basic_report = ocr_quality_service.evaluate_ocr_quality(basic_ocr_result)

    if basic_report.is_good and not force_advanced:
        return basic_ocr_result, basic_processed_path, "basic"

    advanced_processed_path = image_processing_service.preprocess_image_advanced(
        image_path,
        advanced_output_path,
    )
    advanced_ocr_result = ocr_service.run_ocr(advanced_processed_path)
    advanced_report = ocr_quality_service.evaluate_ocr_quality(advanced_ocr_result)

    # Se elige por score combinado para equilibrar legibilidad y confianza.
    best_result = ocr_quality_service.choose_best_ocr_result(
        primary_result=basic_ocr_result,
        primary_report=basic_report,
        secondary_result=advanced_ocr_result,
        secondary_report=advanced_report,
    )

    if best_result == advanced_ocr_result:
        return advanced_ocr_result, advanced_processed_path, "advanced"

    return basic_ocr_result, basic_processed_path, "basic"
