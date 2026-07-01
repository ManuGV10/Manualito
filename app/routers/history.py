"""Endpoints HTTP para historial persistente y reportes básicos."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.schemas.history import AnswerReportCreate, AnswerReportRead, HistoryQuestionRead
from app.schemas.manual_llm import ManualAnswerSourceRead
from app.services import history_repo, report_repo
from app.services.auth_dependencies import get_current_user

router = APIRouter(prefix="/history", tags=["history"])
db_dependency = Annotated[Session, Depends(get_db)]
current_user_dependency = Annotated[User, Depends(get_current_user)]


@router.get("/questions", response_model=list[HistoryQuestionRead])
def list_history_questions(
    db: db_dependency,
    current_user: current_user_dependency,
    manual_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
):
    """Lista el historial de preguntas del usuario autenticado."""

    entries = history_repo.list_by_user_id(
        db,
        current_user.id,
        manual_id=manual_id,
        skip=skip,
        limit=limit,
    )

    return [
        HistoryQuestionRead(
            id=entry.id,
            manual_id=entry.manual_id,
            manual_title=entry.manual_title,
            question=entry.question,
            answer=entry.answer,
            insufficient_context=bool(entry.insufficient_context),
            confidence=entry.confidence,
            sources=[
                ManualAnswerSourceRead(**source)
                for source in (entry.sources_json or [])
            ],
            created_at=entry.created_at,
        )
        for entry in entries
    ]


@router.post("/questions/{history_entry_id}/report", response_model=AnswerReportRead, status_code=201)
def create_answer_report(
    history_entry_id: int,
    payload: AnswerReportCreate,
    db: db_dependency,
    current_user: current_user_dependency,
):
    """Crea un reporte básico sobre una respuesta del historial propio."""

    history_entry = history_repo.get_by_id_and_user_id(db, history_entry_id, current_user.id)
    if history_entry is None:
        raise HTTPException(status_code=404, detail="No existe esa entrada de historial para el usuario actual.")

    report = report_repo.create(
        db,
        history_entry_id=history_entry.id,
        user_id=current_user.id,
        manual_id=history_entry.manual_id,
        reason=payload.reason,
        details=payload.details,
    )
    db.commit()
    db.refresh(report)
    return report
