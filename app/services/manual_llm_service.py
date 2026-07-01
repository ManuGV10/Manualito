"Servicio encargado de unir la búsqueda RAG con el proveedor LLM para responder preguntas y generar resúmenes de manuales."

from __future__ import annotations

from langdetect import LangDetectException, detect
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.manual import Manual, ManualRagStatus, ManualStatus
from app.models.manual_summary import ManualSummary
from app.schemas.manual_llm import ManualAnswerRead, ManualAnswerSourceRead, ManualQuestionCreate, ManualSummaryRead
from app.services import history_repo, manual_chunks_repo, manual_repo, manual_summary_repo
from app.services.google_genai_llm_provider import GoogleGenAILLMProvider
from app.services.llm_provider import LLMProviderProtocol
from app.services.guest_session_service import (
    SessionActor,
    register_guest_question_asked,
    require_guest_capacity_for_question,
)
from app.services.manual_access_service import ensure_manual_access, get_manual_or_404
from app.services.manual_search_service import ManualSearchService
from app.services.vector_store_service import QueryResultChunk

CURRENT_SUMMARY_VERSION = settings.MANUAL_SUMMARY_VERSION

class ManualLLMService:
    """Servicio de aplicación que une RAG + proveedor LLM."""

    def __init__(
        self,
        *,
        search_service: ManualSearchService | None = None,
        llm_provider: LLMProviderProtocol | None = None,
    ) -> None:
        self.search_service = search_service or ManualSearchService()
        self.llm_provider = llm_provider or GoogleGenAILLMProvider()

    def ask_manual_question(
        self,
        db: Session,
        *,
        manual_id: int,
        payload: ManualQuestionCreate,
        actor: SessionActor | None = None,
    ) -> ManualAnswerRead:
        """Responde una pregunta del usuario sobre un manual.
        
        Args:
            db: Sesión de base de datos.
            manual_id: ID del manual a consultar.
            payload: ManualQuestionCreate con la pregunta y parámetros de búsqueda.

        Returns:
            ManualAnswerRead con la respuesta generada, fuentes y metadatos.
        """
        manual = self._get_ready_manual(db, manual_id, actor)
        question_language = self._detect_question_language(payload.question)

        if actor is not None and actor.guest_session is not None:
            require_guest_capacity_for_question(actor.guest_session)

        retrieved_chunks = self.search_service.search_manual(
            db,
            manual_id=manual_id,
            query=payload.question,
        )

        if not retrieved_chunks:
            return ManualAnswerRead(
                manual_id=manual_id,
                question=payload.question,
                answer=self._build_no_context_answer(question_language),
                insufficient_context=True,
                confidence=0.0,
                sources=[],
            )

        llm_output = self.llm_provider.answer_question(
            manual_title=manual.title,
            manual_language=manual.language,
            question_language=question_language,
            question=payload.question,
            retrieved_chunks=retrieved_chunks,
        )

        sources = self._sanitize_sources(
            requested_sources=llm_output.used_sources,
            retrieved_chunks=retrieved_chunks,
        )

        response = ManualAnswerRead(
            manual_id=manual_id,
            question=payload.question,
            answer=llm_output.answer,
            insufficient_context=llm_output.insufficient_context,
            confidence=llm_output.confidence,
            sources=sources,
        )
        if actor is not None and actor.user is not None:
            try:
                history_entry = history_repo.create(
                    db,
                    user_id=actor.user.id,
                    manual_id=manual_id,
                    manual_title=manual.title,
                    question=payload.question,
                    answer=llm_output.answer,
                    insufficient_context=llm_output.insufficient_context,
                    confidence=llm_output.confidence,
                    sources=sources,
                )
                db.commit()
                db.refresh(history_entry)
                response.history_entry_id = history_entry.id
            except Exception:
                db.rollback()

        if actor is not None and actor.guest_session is not None:
            register_guest_question_asked(db, actor.guest_session)

        return response

    def generate_manual_summary(
        self,
        db: Session,
        *,
        manual_id: int,
        actor: SessionActor | None = None,
        require_ready_status: bool = True,
    ) -> ManualSummaryRead:
        """Genera un resumen estructurado del manual.
        
        Args:
            db: Sesión de base de datos.
            manual_id: ID del manual a resumir.
        Returns:
            ManualSummaryRead con el resumen generado y metadatos.

        Raises:
            HTTPException 409 si el manual no tiene chunks.
        """
        manual = self._get_summary_eligible_manual(
            db,
            manual_id,
            actor,
            require_ready_status=require_ready_status,
        )
        persisted_summary = manual_summary_repo.get_by_manual_id(db, manual_id)

        if self._is_summary_valid(manual, persisted_summary):
            return self._to_summary_read(persisted_summary)

        chunks = manual_chunks_repo.list_by_manual_id(db, manual_id)
        if not chunks:
            raise HTTPException(
                status_code=409,
                detail="El manual no tiene chunks persistidos para resumir.",
            )

        llm_output = self.llm_provider.summarize_manual(
            manual_title=manual.title,
            manual_language=manual.language,
            chunks=chunks,
            length="long",
        )

        if manual.rag_index_version is None:
            raise HTTPException(
                status_code=409,
                detail="El manual no tiene rag_index_version disponible para persistir el resumen.",
            )

        if manual.rag_last_indexed_at is None:
            raise HTTPException(
                status_code=409,
                detail="El manual no tiene rag_last_indexed_at disponible para persistir el resumen.",
            )

        persisted_summary = manual_summary_repo.upsert(
            db,
            manual_id=manual_id,
            llm_summary=llm_output,
            rag_index_version=manual.rag_index_version,
            rag_last_indexed_at=manual.rag_last_indexed_at,
            summary_version=CURRENT_SUMMARY_VERSION,
        )
        db.commit()
        db.refresh(persisted_summary)

        return self._to_summary_read(persisted_summary)

    @staticmethod
    def _sanitize_sources(
        *,
        requested_sources,
        retrieved_chunks: list[QueryResultChunk],
    ) -> list[ManualAnswerSourceRead]:
        """Filtra fuentes inventadas por el LLM y conserva solo las recuperadas por RAG.
        
        Args:
            requested_sources: Fuentes (vector_id, page_number, chunk_index) solicitadas por el LLM en su respuesta.
            retrieved_chunks: Lista de chunks realmente recuperados por RAG para la pregunta.
            
        Returns:
            Lista de fuentes sanitizadas.
        """
        retrieved_by_vector_id = {
            item.vector_id: item
            for item in retrieved_chunks
        }

        sanitized: list[ManualAnswerSourceRead] = []
        seen_vector_ids: set[str] = set()

        # Solo incluimos las fuentes que el LLM realmente usó y que fueron recuperadas por RAG
        for source in requested_sources:
            matched = retrieved_by_vector_id.get(source.vector_id)
            if matched is None or source.vector_id in seen_vector_ids:
                continue

            seen_vector_ids.add(source.vector_id)

            sanitized.append(
                ManualAnswerSourceRead(
                    vector_id=matched.vector_id,
                    page_number=matched.metadata.page_number or source.page_number,
                    chunk_index=matched.metadata.chunk_index or source.chunk_index,
                    distance=matched.distance,
                )
            )

        return sanitized

    @staticmethod
    def _get_ready_manual(db: Session, manual_id: int, actor: SessionActor | None) -> Manual:
        """Recupera un manual y valida que su índice RAG esté listo.
        
        Args:
            db: Sesión de base de datos.
            manual_id: ID del manual a recuperar.
            
        Returns:
            Manual listo para consultas LLM.

        Raises:
            HTTPException 404 si el manual no existe.
            HTTPException 409 si el manual no está listo para consultas LLM.
        """
        manual = ensure_manual_access(db, manual_id, actor)

        if manual.rag_status != ManualRagStatus.READY or manual.status != ManualStatus.READY:
            raise HTTPException(
                status_code=409,
                detail="El manual todavía no está listo para consultas LLM. rag y rag_status deben ser READY.",
            )

        return manual

    @staticmethod
    def _get_summary_eligible_manual(
        db: Session,
        manual_id: int,
        actor: SessionActor | None,
        *,
        require_ready_status: bool,
    ) -> Manual:
        """Recupera un manual apto para generar el resumen persistido."""

        manual = (
            get_manual_or_404(db, manual_id)
            if actor is None and not require_ready_status
            else ensure_manual_access(db, manual_id, actor)
        )

        if manual.rag_status != ManualRagStatus.READY:
            raise HTTPException(
                status_code=409,
                detail="El manual todavía no tiene el índice RAG listo para generar el resumen.",
            )

        if require_ready_status and manual.status != ManualStatus.READY:
            raise HTTPException(
                status_code=409,
                detail="El manual todavía no está listo para consultar su resumen.",
            )

        if not require_ready_status and manual.status not in {
            ManualStatus.OCR_COMPLETED,
            ManualStatus.READY,
            ManualStatus.ERROR,
        }:
            raise HTTPException(
                status_code=409,
                detail="El manual todavía no está en un punto válido para cerrar el resumen del pipeline.",
            )

        return manual

    @staticmethod
    def _is_summary_valid(manual: Manual, summary: ManualSummary | None) -> bool:
        """Comprueba si el resumen persistido sigue vigente para el manual."""

        if summary is None or manual.rag_index_version is None:
            return False

        return (
            summary.rag_index_version == manual.rag_index_version
            and summary.rag_last_indexed_at == manual.rag_last_indexed_at
            and summary.summary_version == CURRENT_SUMMARY_VERSION
        )

    @staticmethod
    def _to_summary_read(summary: ManualSummary) -> ManualSummaryRead:
        """Convierte el modelo persistido al contrato HTTP del resumen."""

        return ManualSummaryRead(
            manual_id=summary.manual_id,
            summary=summary.summary,
            objective=summary.objective,
            setup=summary.setup,
            turn_flow=summary.turn_flow,
            scoring_or_win_condition=summary.scoring_or_win_condition,
            important_rules=list(summary.important_rules or []),
            ambiguities_or_missing_info=list(summary.ambiguities_or_missing_info or []),
        )

    @staticmethod
    def _detect_question_language(question: str) -> str | None:
        """Detecta el idioma dominante de la pregunta del usuario."""

        normalized = (question or "").strip()
        if len(normalized) < 4:
            return None

        try:
            detected = detect(normalized)
        except LangDetectException:
            return None

        detected = (detected or "").strip().lower()
        return detected or None

    @staticmethod
    def _build_no_context_answer(question_language: str | None) -> str:
        """Devuelve el fallback de sin contexto en el idioma de la pregunta."""

        normalized = (question_language or "").strip().lower()
        if normalized.startswith("en"):
            return "I could not find relevant fragments in the manual to answer that question."
        if normalized.startswith("gl"):
            return "Non atopei fragmentos relevantes do manual para responder esa pregunta."
        return "No he encontrado fragmentos relevantes del manual para responder."
