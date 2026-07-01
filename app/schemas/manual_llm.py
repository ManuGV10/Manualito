"""Esquemas Pydantic para la lógica de preguntas y resúmenes sobre manuales de juegos, incluyendo tanto los payloads HTTP como las estructuras internas usadas para interactuar con el proveedor LLM."""

from __future__ import annotations

from pydantic import BaseModel, Field


# =========================
# Schemas HTTP
# =========================

class ManualQuestionCreate(BaseModel):
    """Payload para preguntar sobre un manual.
    
    Attributes:
        question: Texto de la pregunta, entre 2 y 2000 caracteres.
    """

    question: str = Field(min_length=2, max_length=2000)


class ManualAnswerSourceRead(BaseModel):
    """Fuente concreta usada para construir la respuesta.
    
    Attributes:
        vector_id: ID del vector del chunk utilizado como fuente.
        page_number: Número de página de la que se extrajo el chunk.
        chunk_index: Índice del chunk dentro de la página.
        distance: Distancia del chunk al vector de consulta, si está disponible.
    """

    vector_id: str
    page_number: int
    chunk_index: int
    distance: float | None = None


class ManualAnswerRead(BaseModel):
    """Respuesta final devuelta al frontend.
    
    Attributes:
        manual_id: ID del manual al que se hizo la pregunta.
        question: Texto de la pregunta realizada por el usuario.
        answer: Texto de la respuesta generada por el LLM.
        insufficient_context: Indica si el LLM consideró que no había suficiente contexto para responder adecuadamente.
        confidence: Nivel de confianza del LLM en la respuesta, entre 0.0 y 1.0.
        sources: Lista de fuentes concretas (chunks) utilizadas para construir la respuesta.
        history_entry_id: Identificador del historial persistido, cuando exista para un usuario registrado.
    """

    manual_id: int
    question: str
    answer: str
    insufficient_context: bool = False
    confidence: float = Field(ge=0.0, le=1.0)
    sources: list[ManualAnswerSourceRead] = Field(default_factory=list)
    history_entry_id: int | None = None


class ManualSummaryRead(BaseModel):
    """Resumen estructurado del manual.
    
    Attributes:
        manual_id: ID del manual resumido.
        summary: Texto del resumen generado por el LLM.
        objective: Objetivo o propósito del juego descrito en el manual, si está disponible.
        setup: Descripción de la preparación o disposición inicial del juego, si está disponible.
        turn_flow: Descripción del flujo de turnos o fases del juego, si está disponible.
        scoring_or_win_condition: Descripción de las condiciones de puntuación o victoria del juego, si está disponible.
        important_rules: Lista de reglas importantes extraídas del manual.
        ambiguities_or_missing_info: Lista de ambigüedades o información faltante detectada en el manual.
    """

    manual_id: int
    summary: str
    objective: str | None = None
    setup: str | None = None
    turn_flow: str | None = None
    scoring_or_win_condition: str | None = None
    important_rules: list[str] = Field(default_factory=list)
    ambiguities_or_missing_info: list[str] = Field(default_factory=list)


# =========================
# Schemas internos LLM
# =========================

class LLMSourceRef(BaseModel):
    """Referencia interna a un chunk utilizado por el proveedor LLM.
    
    Attributes:
        vector_id: ID del vector del chunk utilizado como fuente.
        page_number: Número de página de la que se extrajo el chunk.
        chunk_index: Índice del chunk dentro de la página.

    """

    vector_id: str
    page_number: int
    chunk_index: int


class LLMQuestionAnswer(BaseModel):
    """Salida estructurada interna del proveedor LLM para preguntas.
    
    Attributes:
        answer: Texto de la respuesta generada por el LLM.
        insufficient_context: Indica si el LLM consideró que no había suficiente contexto para responder adecuadamente.
        confidence: Nivel de confianza del LLM en la respuesta, entre 0.0 y 1.0.
        used_sources: Lista de referencias a los chunks utilizados como fuentes.
    """

    answer: str
    insufficient_context: bool = False
    confidence: float = Field(ge=0.0, le=1.0)
    used_sources: list[LLMSourceRef] = Field(default_factory=list)

class LLMManualSummary(BaseModel):
    """Salida estructurada interna del proveedor LLM para el resumen final.
    
    Attributes:
        summary: Texto del resumen generado por el LLM.
        objective: Objetivo o propósito del juego descrito en el manual, si está disponible.
        setup: Descripción de la preparación o disposición inicial del juego, si está disponible.
        turn_flow: Descripción del flujo de turnos o fases del juego, si está disponible.
        scoring_or_win_condition: Descripción de las condiciones de puntuación o victoria del juego, si está disponible.
        important_rules: Lista de reglas importantes extraídas del manual.
        ambiguities_or_missing_info: Lista de ambigüedades o información faltante detectada en el manual.
    """

    summary: str
    objective: str | None = None
    setup: str | None = None
    turn_flow: str | None = None
    scoring_or_win_condition: str | None = None
    important_rules: list[str] = Field(default_factory=list)
    ambiguities_or_missing_info: list[str] = Field(default_factory=list)
