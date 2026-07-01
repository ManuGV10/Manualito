"""Modelo ORM para los chunks de texto generados a partir de las páginas de los manuales."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.sql import func

from app.db.base import Base

class ManualChunk(Base):
    __tablename__ = "manual_chunks"

    __table_args__ = (
        UniqueConstraint(
            "manual_id",
            "page_number",
            "chunk_index",
            name="uq_manual_page_chunk",
            ),
    )

    id = Column(Integer, primary_key=True, index=True)
    manual_id = Column(ForeignKey("manuals.id"), nullable=False)
    page_id = Column(ForeignKey("manual_pages.id"), nullable=False)
    page_number = Column(Integer, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    text = Column(String, nullable=False)
    language = Column(String, nullable=True)
    start_offset = Column(Integer, nullable=True)
    end_offset = Column(Integer, nullable=True)
    embedding_model = Column(String, nullable=True)
    rag_index_version = Column(Integer, nullable=True)
    vector_id = Column(String, nullable=False, unique=True)
    char_count = Column(Integer, nullable=False)
    token_count = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())