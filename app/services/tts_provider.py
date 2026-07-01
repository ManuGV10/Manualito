"""Contrato de proveedor TTS para Manualito."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(slots=True)
class SynthesizedAudio:
    """Representa un audio sintetizado por el proveedor TTS."""

    content: bytes
    mime_type: str
    extension: str
    voice_key: str
    language_code: str


class TTSProviderProtocol(Protocol):
    """Contrato mínimo para sintetizar audio a partir de texto."""

    def synthesize(self, *, text: str, language_hint: str | None = None) -> SynthesizedAudio:
        """Sintetiza audio para el texto dado."""
