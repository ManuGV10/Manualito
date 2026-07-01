"""Endpoints HTTP para texto a voz sobre manuales."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.manual_tts import ManualAnswerTTSCreate, ManualTTSRead
from app.services.auth_dependencies import get_optional_session_actor
from app.services.guest_session_service import SessionActor
from app.services.manual_tts_service import ManualTTSService

router = APIRouter(prefix="/manuals/{manual_id}/tts", tags=["manual_tts"])
db_dependency = Annotated[Session, Depends(get_db)]
optional_actor_dependency = Annotated[SessionActor, Depends(get_optional_session_actor)]

service = ManualTTSService()


@router.post("/summary", response_model=ManualTTSRead)
def synthesize_manual_summary(
    manual_id: int,
    db: db_dependency,
    actor: optional_actor_dependency,
):
    """Obtiene o genera el audio del resumen canónico del manual."""

    return service.get_summary_audio(
        db,
        manual_id=manual_id,
        actor=actor,
    )


@router.post("/answer", response_model=ManualTTSRead)
def synthesize_manual_answer(
    manual_id: int,
    payload: ManualAnswerTTSCreate,
    db: db_dependency,
    actor: optional_actor_dependency,
):
    """Obtiene o genera el audio de una respuesta concreta del chat."""

    return service.get_answer_audio(
        db,
        manual_id=manual_id,
        answer_text=payload.answer_text,
        actor=actor,
    )
