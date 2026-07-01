"""Modelos ORM relacionados con manuales."""

import enum

from sqlalchemy import Column, DateTime, Enum as SQLEnum, ForeignKey, Integer, String
from sqlalchemy.sql import func

from app.db.base import Base


class ManualStatus(str, enum.Enum):
    """Estados posibles del ciclo de vida de un manual."""

    CREATED = "CREATED"
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    OCR_RUNNING = "OCR_RUNNING"
    OCR_COMPLETED = "OCR_COMPLETED"
    READY = "READY"
    ERROR = "ERROR"

class ManualRagStatus(str, enum.Enum):
    """Estados posibles del ciclo de vida del subsistema RAG."""

    NOT_STARTED = "NOT_STARTED"
    INDEXING = "INDEXING"
    READY = "READY"
    ERROR = "ERROR"


class ManualVisibility(str, enum.Enum):
    """Visibilidad funcional de un manual."""

    TEMPORARY = "TEMPORARY"
    PRIVATE = "PRIVATE"
    PUBLIC = "PUBLIC"


class Manual(Base):
    """Entidad persistente para un manual subido por el usuario."""

    __tablename__ = "manuals"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    guest_session_id = Column(
        Integer,
        ForeignKey("guest_sessions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title = Column(String, index=True)
    language = Column(String, index=True)
    visibility = Column(
        SQLEnum(ManualVisibility),
        nullable=False,
        default=ManualVisibility.PRIVATE,
        server_default=ManualVisibility.PRIVATE.value,
        index=True,
    )

    # Estado del manual en el proceso de carga y OCR
    status = Column(SQLEnum(ManualStatus), nullable=False, default=ManualStatus.CREATED)
    rag_status = Column(SQLEnum(ManualRagStatus), nullable=False, default=ManualRagStatus.NOT_STARTED)

    storage_path = Column(String, nullable=True)
    error_message = Column(String, nullable=True)
    total_pages = Column(Integer, nullable=True)
    processed_pages = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    rag_error_message = Column(String, nullable=True)
    rag_last_indexed_at = Column(DateTime(timezone=True), nullable=True)
    rag_index_version = Column(Integer, nullable=True)
