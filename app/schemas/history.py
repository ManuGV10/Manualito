"""Schemas HTTP para historial de preguntas y reportes básicos."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.manual_llm import ManualAnswerSourceRead

ReportReason = Literal["incorrect", "unclear", "incomplete", "irrelevant"]


class HistoryQuestionRead(BaseModel):
    """Entrada persistida del historial del usuario registrado."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    manual_id: int
    manual_title: str
    question: str
    answer: str
    insufficient_context: bool
    confidence: float = Field(ge=0.0, le=1.0)
    sources: list[ManualAnswerSourceRead]
    created_at: datetime


class AnswerReportCreate(BaseModel):
    """Payload para reportar una respuesta problemática."""

    reason: ReportReason
    details: str | None = Field(default=None, max_length=2000)


class AnswerReportRead(BaseModel):
    """Representación pública de un reporte creado."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    history_entry_id: int
    manual_id: int
    reason: ReportReason
    details: str | None = None
    created_at: datetime
