"""Servicios de análisis y preprocesado de imágenes para OCR."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import cv2
import numpy as np


@dataclass(frozen=True)
class ImageQualityMetrics:
    """Métricas básicas para evaluar legibilidad de una imagen.

    Attributes:
        blur_score: Varianza del Laplaciano; valores bajos implican más desenfoque.
        mean_brightness: Brillo medio de la imagen en rango 0..255.
        contrast_std: Desviación estándar de niveles de gris como proxy de contraste.
        width: Ancho de la imagen en píxeles.
        height: Alto de la imagen en píxeles.
    """

    blur_score: float
    mean_brightness: float
    contrast_std: float
    width: int
    height: int


MIN_BLUR_SCORE = 80.0
MIN_CONTRAST_STD = 35.0


def analyze_image_quality(image_path: Path) -> ImageQualityMetrics:
    """Calcula métricas de calidad de imagen para decidir preprocesado.

    Args:
        image_path: Ruta de la imagen de entrada.

    Returns:
        ImageQualityMetrics: Métricas agregadas de nitidez, brillo y contraste.

    Raises:
        ValueError: Si no es posible leer la imagen.
    """
    img = _imread_color(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # La varianza del Laplaciano es una señal rápida de nitidez perceptual.
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    mean_brightness = float(np.mean(gray))
    contrast_std = float(np.std(gray))
    h, w = gray.shape

    return ImageQualityMetrics(
        blur_score=blur_score,
        mean_brightness=mean_brightness,
        contrast_std=contrast_std,
        width=w,
        height=h,
    )


def needs_advanced_processing(metrics: ImageQualityMetrics) -> bool:
    """Indica si conviene aplicar preprocesado avanzado.

    Args:
        metrics: Métricas de calidad calculadas para la imagen.

    Returns:
        bool: `True` si la imagen presenta indicios de mala calidad.
    """
    if metrics.blur_score < MIN_BLUR_SCORE:
        return True
    if metrics.contrast_std < MIN_CONTRAST_STD:
        return True
    if metrics.mean_brightness < 60 or metrics.mean_brightness > 210:
        return True
    return False


def preprocess_image_basic(image_path: Path, output_path: Optional[Path] = None) -> Path:
    """Aplica un preprocesado ligero para mejorar OCR en imágenes aceptables.

    Pasos aplicados:
    - Conversión a escala de grises.
    - Mejora de contraste local con CLAHE.
    - Suavizado gaussiano ligero.

    Args:
        image_path: Ruta de la imagen de entrada.
        output_path: Ruta de salida. Si es `None`, se deriva automáticamente.

    Returns:
        Path: Ruta donde se escribió la imagen procesada.

    Raises:
        ValueError: Si falla lectura o escritura de imagen.
    """
    img = _imread_color(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # CLAHE mejora contraste local sin saturar tanto como ecualización global.
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gray = clahe.apply(gray)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)

    output_path = output_path or _derived_path(image_path, suffix="_basic")
    _imwrite_gray(output_path, gray)
    return output_path


def preprocess_image_advanced(image_path: Path, output_path: Optional[Path] = None) -> Path:
    """Aplica preprocesado avanzado para casos de baja calidad.

    Pasos aplicados:
    - Conversión a escala de grises.
    - Corrección de iluminación por normalización local.
    - Binarización adaptativa.
    - Corrección de inclinación (deskew).

    Args:
        image_path: Ruta de la imagen de entrada.
        output_path: Ruta de salida. Si es `None`, se deriva automáticamente.

    Returns:
        Path: Ruta donde se escribió la imagen procesada.

    Raises:
        ValueError: Si falla lectura o escritura de imagen.
    """
    img = _imread_color(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Estimamos iluminación de fondo para corregir sombras y gradientes.
    background = cv2.GaussianBlur(gray, (0, 0), sigmaX=15, sigmaY=15)
    normalized = cv2.divide(gray, background, scale=255)

    # Umbral adaptativo: mejor rendimiento con variaciones locales de luz.
    binary = cv2.adaptiveThreshold(
        normalized,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        35,
        11,
    )
    deskewed = _deskew_binary_image(binary)

    output_path = output_path or _derived_path(image_path, suffix="_advanced")
    _imwrite_gray(output_path, deskewed)
    return output_path


def _imread_color(image_path: Path) -> np.ndarray:
    """Lee una imagen en color desde disco.

    Args:
        image_path: Ruta de la imagen.

    Returns:
        np.ndarray: Imagen cargada en formato BGR.

    Raises:
        ValueError: Si OpenCV no pudo leer el archivo.
    """
    img = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"No se pudo leer la imagen: {image_path}")
    return img


def _imwrite_gray(output_path: Path, img: np.ndarray) -> None:
    """Escribe una imagen en escala de grises asegurando directorio destino.

    Args:
        output_path: Ruta de salida de la imagen.
        img: Matriz de imagen a persistir.

    Raises:
        ValueError: Si OpenCV no pudo escribir el archivo.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ok = cv2.imwrite(str(output_path), img)
    if not ok:
        raise ValueError(f"No se pudo escribir la imagen: {output_path}")


def _derived_path(image_path: Path, suffix: str) -> Path:
    """Construye una ruta derivada añadiendo un sufijo al nombre base.

    Args:
        image_path: Ruta original de imagen.
        suffix: Sufijo para insertar antes de la extensión.

    Returns:
        Path: Ruta derivada.
    """
    return image_path.with_name(image_path.stem + suffix + image_path.suffix)


def _deskew_binary_image(binary: np.ndarray) -> np.ndarray:
    """Corrige inclinación en imágenes binarias usando caja mínima rotada.

    Args:
        binary: Imagen binaria de entrada.

    Returns:
        np.ndarray: Imagen binaria corregida, o la original si no aplica.
    """
    inv = cv2.bitwise_not(binary)

    coords = cv2.findNonZero(inv)
    if coords is None:
        return binary

    rect = cv2.minAreaRect(coords)
    angle = rect[-1]

    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle

    if abs(angle) < 0.5 or abs(angle) > 25:
        # Evita corregir falsos positivos de inclinación extrema o ruido residual.
        return binary

    h, w = binary.shape
    center = (w // 2, h // 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)

    rotated = cv2.warpAffine(
        binary,
        matrix,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return rotated
