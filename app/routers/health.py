"""Endpoints de verificación de salud de la API."""

from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["health"])
"""Router para operaciones de health check."""


@router.get("/")
def health_check():
    """Devuelve el estado de salud de la aplicación.

    Returns:
        dict[str, str]: Diccionario con el estado operativo actual.
    """
    return {"status": "healthy"}