"""Configuración de conexión y sesión de base de datos."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

engine = create_engine(settings.DATABASE_URL)
"""Motor SQLAlchemy para interactuar con la base de datos."""

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
"""Factory de sesiones SQLAlchemy para operaciones por request."""


def get_db():
    """Provee una sesión de base de datos para dependencias FastAPI.

    Yields:
        Session: Sesión activa para ejecutar consultas y transacciones.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()