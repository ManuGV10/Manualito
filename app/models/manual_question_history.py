"""Modelo ORM para historial persistente de preguntas y respuestas."""

from sqlalchemy import JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.sql import func

from app.db.base import Base


class ManualQuestionHistory(Base):
    """Registro persistente de una interacción de pregunta-respuesta."""

    __tablename__ = "manual_question_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    manual_id = Column(Integer, ForeignKey("manuals.id", ondelete="CASCADE"), nullable=False, index=True)
    manual_title = Column(String, nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    insufficient_context = Column(Boolean, nullable=False, default=False, server_default="false")
    confidence = Column(Float, nullable=False)
    sources_json = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
