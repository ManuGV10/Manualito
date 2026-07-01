"""Servicio de aplicación para TTS de resúmenes y respuestas."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from fastapi import HTTPException
from langdetect import detect
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.manual import Manual, ManualRagStatus, ManualStatus
from app.schemas.manual_tts import ManualTTSRead
from app.services.guest_session_service import SessionActor
from app.services.google_tts_provider import GoogleTTSProvider
from app.services.manual_access_service import ensure_manual_access
from app.services.manual_llm_service import ManualLLMService
from app.services import manual_summary_repo
from app.services.storage_service import StorageService
from app.services.tts_provider import TTSProviderProtocol


class ManualTTSService:
    """Orquesta TTS para resumenes y respuestas ligadas a un manual."""

    def __init__(
        self,
        *,
        llm_service: ManualLLMService | None = None,
        storage_service: StorageService | None = None,
        tts_provider: TTSProviderProtocol | None = None,
    ) -> None:
        self.llm_service = llm_service or ManualLLMService()
        self.storage_service = storage_service or StorageService(settings.STORAGE_DIR)
        self.tts_provider = tts_provider or GoogleTTSProvider()

    def get_summary_audio(
        self,
        db: Session,
        *,
        manual_id: int,
        actor: SessionActor | None = None,
    ) -> ManualTTSRead:
        manual = self._get_ready_manual(db, manual_id, actor)
        persisted_summary = manual_summary_repo.get_by_manual_id(db, manual_id)
        if self.llm_service._is_summary_valid(manual, persisted_summary):
            summary = self.llm_service._to_summary_read(persisted_summary)
        else:
            summary = self.llm_service.generate_manual_summary(
                db,
                manual_id=manual_id,
                actor=actor,
            )
        summary_text = self._build_summary_audio_text(summary)
        language_hint = self._resolve_language_hint(manual.language, summary_text)
        cache_path = self._build_cache_path(
            base_dir=self.storage_service.get_summary_audio_dir(manual_id),
            prefix="summary",
            cache_parts=[
                "summary",
                str(manual_id),
                summary_text,
                manual.language or "",
                str(settings.MANUAL_SUMMARY_VERSION),
                str(manual.rag_index_version or ""),
                manual.rag_last_indexed_at.isoformat() if manual.rag_last_indexed_at else "",
                str(settings.TTS_PROVIDER_VERSION),
            ],
        )
        audio = self._resolve_audio(
            text=summary_text,
            cache_path=cache_path,
            language_hint=language_hint,
        )
        self._prune_stale_cached_audios(
            directory=self.storage_service.get_summary_audio_dir(manual_id),
            prefix="summary",
            keep_path=cache_path,
        )
        return audio

    def get_answer_audio(
        self,
        db: Session,
        *,
        manual_id: int,
        answer_text: str,
        actor: SessionActor | None = None,
    ) -> ManualTTSRead:
        if len(answer_text) > settings.TTS_ANSWER_MAX_CHARS:
            raise HTTPException(
                status_code=422,
                detail=f"La respuesta supera el limite TTS de {settings.TTS_ANSWER_MAX_CHARS} caracteres.",
            )

        manual = self._get_ready_manual(db, manual_id, actor)
        normalized_text = self._normalize_answer_text(answer_text)
        language_hint = self._resolve_language_hint(manual.language, normalized_text)
        cache_path = self._build_cache_path(
            base_dir=self.storage_service.get_answer_audio_dir(manual_id),
            prefix="answer",
            cache_parts=[
                "answer",
                str(manual_id),
                normalized_text,
                language_hint or "",
                str(settings.TTS_PROVIDER_VERSION),
            ],
        )
        return self._resolve_audio(
            text=normalized_text,
            cache_path=cache_path,
            language_hint=language_hint,
        )

    def _resolve_audio(
        self,
        *,
        text: str,
        cache_path: Path,
        language_hint: str | None,
    ) -> ManualTTSRead:
        if cache_path.exists():
            return self._to_audio_read(cache_path, cache_hit=True)

        cache_path.parent.mkdir(parents=True, exist_ok=True)
        synthesized = self.tts_provider.synthesize(
            text=text,
            language_hint=language_hint,
        )
        cache_path.write_bytes(synthesized.content)
        return self._to_audio_read(cache_path, cache_hit=False)

    @staticmethod
    def _prune_stale_cached_audios(
        *,
        directory: Path,
        prefix: str,
        keep_path: Path,
    ) -> None:
        if not directory.exists():
            return

        for candidate in directory.glob(f"{prefix}_*.mp3"):
            if candidate == keep_path:
                continue
            try:
                candidate.unlink()
            except FileNotFoundError:
                continue

    @staticmethod
    def _get_ready_manual(db: Session, manual_id: int, actor: SessionActor | None) -> Manual:
        manual = ensure_manual_access(db, manual_id, actor)

        if manual.rag_status != ManualRagStatus.READY or manual.status != ManualStatus.READY:
            raise HTTPException(
                status_code=409,
                detail="El manual todavia no esta listo para generar audio.",
            )

        return manual

    @staticmethod
    def _build_summary_audio_text(summary) -> str:
        sections: list[str] = [summary.summary.strip()]

        optional_blocks = [
            summary.objective,
            summary.setup,
            summary.turn_flow,
            summary.scoring_or_win_condition,
        ]
        sections.extend(block.strip() for block in optional_blocks if block and block.strip())

        if summary.important_rules:
            rules_block = "Reglas importantes: " + " ".join(
                rule.strip() for rule in summary.important_rules if rule.strip()
            )
            sections.append(rules_block)

        if summary.ambiguities_or_missing_info:
            ambiguities_block = "Ambiguedades o faltantes: " + " ".join(
                item.strip() for item in summary.ambiguities_or_missing_info if item.strip()
            )
            sections.append(ambiguities_block)

        return "\n\n".join(section for section in sections if section)

    @staticmethod
    def _normalize_answer_text(answer_text: str) -> str:
        normalized = " ".join(answer_text.strip().split())
        if len(normalized) < 2:
            raise HTTPException(status_code=422, detail="La respuesta no contiene texto suficiente para generar audio.")
        return normalized

    @staticmethod
    def _resolve_language_hint(manual_language: str | None, text: str) -> str | None:
        normalized_manual_language = (manual_language or "").strip().lower()
        if normalized_manual_language.startswith(("gl", "es", "en")):
            return normalized_manual_language

        try:
            detected = detect(text)
            if detected:
                return detected
        except Exception:
            pass

        return manual_language

    @staticmethod
    def _build_cache_path(
        *,
        base_dir: Path,
        prefix: str,
        cache_parts: list[str],
    ) -> Path:
        digest = sha256("||".join(cache_parts).encode("utf-8")).hexdigest()[:24]
        return base_dir / f"{prefix}_{digest}.mp3"

    @staticmethod
    def _to_audio_read(cache_path: Path, *, cache_hit: bool) -> ManualTTSRead:
        storage_root = Path(settings.STORAGE_DIR)
        relative_path = cache_path.relative_to(storage_root).as_posix()
        return ManualTTSRead(
            audio_url=f"/storage/{relative_path}",
            mime_type="audio/mpeg",
            cache_hit=cache_hit,
        )
