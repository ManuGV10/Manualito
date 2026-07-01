"""Modelo ORM para resúmenes canónicos persistidos por manual."""

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, Text
from sqlalchemy.sql import func

from app.db.base import Base


class ManualSummary(Base):
    """Resumen canónico persistido y versionado de un manual."""

    __tablename__ = "manual_summaries"

    id = Column(Integer, primary_key=True, index=True)
    manual_id = Column(
        Integer,
        ForeignKey("manuals.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    summary = Column(Text, nullable=False)
    objective = Column(Text, nullable=True)
    setup = Column(Text, nullable=True)
    turn_flow = Column(Text, nullable=True)
    scoring_or_win_condition = Column(Text, nullable=True)
    important_rules = Column(JSON, nullable=False, default=list)
    ambiguities_or_missing_info = Column(JSON, nullable=False, default=list)
    rag_index_version = Column(Integer, nullable=False)
    rag_last_indexed_at = Column(DateTime(timezone=True), nullable=False)
    summary_version = Column(Integer, nullable=False)
    generated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
