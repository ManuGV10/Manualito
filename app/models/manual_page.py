"""Modelos ORM relacionados con páginas de manuales."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.sql import func

from app.db.base import Base


class ManualPage(Base):
    """Entidad persistente para el contenido de una página procesada."""

    __tablename__ = "manual_pages"

    __table_args__ = (
        UniqueConstraint("manual_id", "page_number", name="uq_manual_page_number"),
    )

    id = Column(Integer, primary_key=True, index=True)
    manual_id = Column(Integer, ForeignKey("manuals.id", ondelete="CASCADE"), nullable=False)
    page_number = Column(Integer, nullable=False)
    ocr_text = Column(String, nullable=True)
    clean_text = Column(String, nullable=True)
    image_path = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())