"""Definición del protocolo para proveedores LLM en el proyecto."""

from __future__ import annotations

from typing import Protocol

from app.models.manual_chunk import ManualChunk
from app.schemas.manual_llm import LLMManualSummary, LLMQuestionAnswer
from app.services.vector_store_service import QueryResultChunk


class LLMProviderProtocol(Protocol):
    """Contrato mínimo para cualquier proveedor LLM del proyecto."""

    def answer_question(
        self,
        *,
        manual_title: str,
        manual_language: str | None,
        question_language: str | None,
        question: str,
        retrieved_chunks: list[QueryResultChunk],
    ) -> LLMQuestionAnswer:
        """Responde una pregunta usando únicamente el contexto recuperado."""
        ...

    def summarize_manual(
        self,
        *,
        manual_title: str,
        manual_language: str | None,
        chunks: list[ManualChunk],
        length: str = "medium",
    ) -> LLMManualSummary:
        """Genera un resumen estructurado del manual."""
        ...
