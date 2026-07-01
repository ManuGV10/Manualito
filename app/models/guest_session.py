"""Modelo ORM de sesión invitada temporal."""

from sqlalchemy import Boolean, Column, DateTime, Integer, String, text
from sqlalchemy.sql import func

from app.db.base import Base


class GuestSession(Base):
    """Entidad persistente para sesiones invitadas con token opaco."""

    __tablename__ = "guest_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_token_hash = Column(String, unique=True, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_seen_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    manuals_created_count = Column(Integer, nullable=False, default=0, server_default=text("0"))
    questions_asked_count = Column(Integer, nullable=False, default=0, server_default=text("0"))
    is_active = Column(Boolean, nullable=False, default=True, server_default=text("true"))
