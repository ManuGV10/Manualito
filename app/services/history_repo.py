"""Acceso SQL para historial de preguntas y respuestas."""

from sqlalchemy.orm import Session

from app.models.manual_question_history import ManualQuestionHistory
from app.schemas.manual_llm import ManualAnswerSourceRead


def create(
    db: Session,
    *,
    user_id: int,
    manual_id: int,
    manual_title: str,
    question: str,
    answer: str,
    insufficient_context: bool,
    confidence: float,
    sources: list[ManualAnswerSourceRead],
) -> ManualQuestionHistory:
    """Crea una entrada de historial persistente para un usuario registrado."""

    entry = ManualQuestionHistory(
        user_id=user_id,
        manual_id=manual_id,
        manual_title=manual_title,
        question=question,
        answer=answer,
        insufficient_context=1 if insufficient_context else 0,
        confidence=confidence,
        sources_json=[source.model_dump() for source in sources],
    )
    db.add(entry)
    db.flush()
    return entry


def list_by_user_id(
    db: Session,
    user_id: int,
    *,
    manual_id: int | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[ManualQuestionHistory]:
    """Lista historial del usuario autenticado con orden reciente primero."""

    query = db.query(ManualQuestionHistory).filter(ManualQuestionHistory.user_id == user_id)

    if manual_id is not None:
        query = query.filter(ManualQuestionHistory.manual_id == manual_id)

    return (
        query.order_by(ManualQuestionHistory.created_at.desc(), ManualQuestionHistory.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_by_id_and_user_id(
    db: Session,
    history_entry_id: int,
    user_id: int,
) -> ManualQuestionHistory | None:
    """Recupera una entrada concreta del historial del usuario autenticado."""

    return (
        db.query(ManualQuestionHistory)
        .filter(
            ManualQuestionHistory.id == history_entry_id,
            ManualQuestionHistory.user_id == user_id,
        )
        .first()
    )
