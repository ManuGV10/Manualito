"""Schemas Pydantic para texto a voz sobre manuales."""

from pydantic import BaseModel, Field


class ManualAnswerTTSCreate(BaseModel):
    """Payload para sintetizar una respuesta concreta del chat."""

    answer_text: str = Field(min_length=2, max_length=6000)


class ManualTTSRead(BaseModel):
    """Metadata devuelta al frontend para reproducir un audio generado."""

    audio_url: str
    mime_type: str = "audio/mpeg"
    cache_hit: bool = False
