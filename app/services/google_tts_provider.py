"""Proveedor TTS basado en Google Cloud Text-to-Speech vía REST."""

from __future__ import annotations

import base64
import re

import google.auth
from google.auth.transport.requests import AuthorizedSession

from app.core.config import settings
from app.services.tts_provider import SynthesizedAudio, TTSProviderProtocol

CLOUD_PLATFORM_SCOPE = "https://www.googleapis.com/auth/cloud-platform"
MAX_TTS_INPUT_BYTES = 4500


class GoogleTTSProvider(TTSProviderProtocol):
    """Sintetiza audio usando Cloud Text-to-Speech con ADC."""

    def __init__(self) -> None:
        credentials, _ = google.auth.default(scopes=[CLOUD_PLATFORM_SCOPE])
        self._session = AuthorizedSession(credentials)

    def synthesize(self, *, text: str, language_hint: str | None = None) -> SynthesizedAudio:
        voice = self._resolve_voice(language_hint)
        parts = self._split_text_for_tts(text)
        audio_chunks = [
            self._synthesize_chunk(chunk, voice=voice)
            for chunk in parts
        ]

        return SynthesizedAudio(
            content=b"".join(audio_chunks),
            mime_type="audio/mpeg",
            extension="mp3",
            voice_key=voice["voice_name"],
            language_code=voice["language_code"],
        )

    def _synthesize_chunk(self, text: str, *, voice: dict[str, str]) -> bytes:
        payload = {
            "input": {"text": text},
            "voice": {
                "languageCode": voice["language_code"],
                "name": voice["voice_name"],
            },
            "audioConfig": {
                "audioEncoding": settings.TTS_AUDIO_ENCODING,
                "speakingRate": settings.TTS_SPEAKING_RATE,
            },
        }

        response = self._session.post(
            settings.GOOGLE_TTS_ENDPOINT,
            json=payload,
            timeout=60,
        )

        if response.status_code >= 400:
            detail = self._extract_error_detail(response)
            raise RuntimeError(f"TTS de Google Cloud fallo: {detail}")

        data = response.json()
        audio_content = data.get("audioContent")
        if not audio_content:
            raise RuntimeError("TTS de Google Cloud no devolvio contenido de audio.")

        return base64.b64decode(audio_content)

    @classmethod
    def _split_text_for_tts(cls, text: str) -> list[str]:
        normalized = re.sub(r"\s+", " ", text).strip()
        if not normalized:
            raise RuntimeError("El texto TTS no contiene contenido sintetizable.")

        if cls._byte_len(normalized) <= MAX_TTS_INPUT_BYTES:
            return [normalized]

        chunks: list[str] = []
        current = ""

        # Priorizamos cortar en frases para que la locucion suene natural.
        sentence_candidates = re.split(r"(?<=[.!?;:])\s+", normalized)
        for sentence in sentence_candidates:
            sentence = sentence.strip()
            if not sentence:
                continue

            if cls._byte_len(sentence) > MAX_TTS_INPUT_BYTES:
                cls._extend_with_word_chunks(chunks, sentence)
                current = ""
                continue

            candidate = f"{current} {sentence}".strip() if current else sentence
            if cls._byte_len(candidate) <= MAX_TTS_INPUT_BYTES:
                current = candidate
                continue

            if current:
                chunks.append(current)
            current = sentence

        if current:
            chunks.append(current)

        return chunks

    @classmethod
    def _extend_with_word_chunks(cls, chunks: list[str], text: str) -> None:
        current = ""
        for word in text.split():
            if cls._byte_len(word) > MAX_TTS_INPUT_BYTES:
                raise RuntimeError(
                    "El texto contiene un token demasiado largo para sintetizarlo con el limite de Google TTS."
                )

            candidate = f"{current} {word}".strip() if current else word
            if cls._byte_len(candidate) <= MAX_TTS_INPUT_BYTES:
                current = candidate
                continue

            if current:
                chunks.append(current)
            current = word

        if current:
            chunks.append(current)

    @staticmethod
    def _byte_len(text: str) -> int:
        return len(text.encode("utf-8"))

    @staticmethod
    def _extract_error_detail(response) -> str:
        try:
            payload = response.json()
        except Exception:
            return response.text or f"HTTP {response.status_code}"

        error = payload.get("error")
        if isinstance(error, dict):
            message = error.get("message")
            if isinstance(message, str) and message:
                return message

        return response.text or f"HTTP {response.status_code}"

    @staticmethod
    def _resolve_voice(language_hint: str | None) -> dict[str, str]:
        normalized = (language_hint or "").strip().lower()

        if normalized.startswith("en"):
            return {
                "language_code": "en-US",
                "voice_name": settings.TTS_VOICE_EN,
            }

        if normalized.startswith("gl"):
            return {
                "language_code": "gl-ES",
                "voice_name": settings.TTS_VOICE_GL,
            }

        return {
            "language_code": "es-ES",
            "voice_name": settings.TTS_VOICE_ES,
        }
