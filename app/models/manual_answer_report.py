"""Modelo ORM para reportes básicos sobre respuestas del sistema."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.sql import func

from app.db.base import Base


class ManualAnswerReport(Base):
    """Reporte persistente asociado a una entrada de historial."""

    __tablename__ = "manual_answer_reports"

    id = Column(Integer, primary_key=True, index=True)
    history_entry_id = Column(
        Integer,
        ForeignKey("manual_question_history.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    manual_id = Column(Integer, ForeignKey("manuals.id", ondelete="CASCADE"), nullable=False, index=True)
    reason = Column(String, nullable=False)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
