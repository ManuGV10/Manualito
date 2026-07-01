"""Modelo ORM de usuario registrado."""

from sqlalchemy import Boolean, Column, DateTime, Integer, String, text
from sqlalchemy.sql import func

from app.db.base import Base


class User(Base):
    """Entidad persistente para usuarios registrados."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, server_default=text("true"))
    preferred_language = Column(String, nullable=False, default="es", server_default=text("'es'"))
    preferred_theme = Column(String, nullable=False, default="system", server_default=text("'system'"))
    avatar_path = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
