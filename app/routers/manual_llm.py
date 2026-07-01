"Endpoint HTTP para interactuar con el LLM (resumen y preguntas) de un manual."

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.manual_llm import (
    ManualAnswerRead,
    ManualQuestionCreate,
    ManualSummaryRead,
)
from app.services.auth_dependencies import get_optional_session_actor
from app.services.guest_session_service import SessionActor
from app.services.manual_llm_service import ManualLLMService

router = APIRouter(prefix="/manuals/{manual_id}/llm", tags=["manual_llm"])
db_dependency = Annotated[Session, Depends(get_db)]
optional_actor_dependency = Annotated[SessionActor, Depends(get_optional_session_actor)]

service = ManualLLMService()


@router.post("/question", response_model=ManualAnswerRead)
def ask_manual_question(
    manual_id: int,
    payload: ManualQuestionCreate,
    db: db_dependency,
    actor: optional_actor_dependency,
):
    """Responde una pregunta sobre un manual usando RAG + LLM.
    
    Args:
        manual_id: ID del manual a consultar.
        payload: ManualQuestionCreate con la pregunta y parámetros de búsqueda.
        db: Sesión de base de datos.

    Returns:
        ManualAnswerRead con la respuesta generada, fuentes y metadatos.
    """
    return service.ask_manual_question(
        db,
        manual_id=manual_id,
        payload=payload,
        actor=actor,
    )


@router.post("/summary", response_model=ManualSummaryRead)
def generate_manual_summary(
    manual_id: int,
    db: db_dependency,
    actor: optional_actor_dependency,
):
    """Genera un resumen estructurado de un manual.
    
    Args:
        manual_id: ID del manual a resumir.
        db: Sesión de base de datos.

    Returns:
        ManualSummaryRead con el resumen generado y metadatos.
    """
    return service.generate_manual_summary(
        db,
        manual_id=manual_id,
        actor=actor,
    )
