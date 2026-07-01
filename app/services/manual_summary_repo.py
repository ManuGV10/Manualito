"""Repositorio SQL para resúmenes canónicos persistidos por manual."""

from sqlalchemy.orm import Session

from app.models.manual_summary import ManualSummary
from app.schemas.manual_llm import LLMManualSummary


def get_by_manual_id(db: Session, manual_id: int) -> ManualSummary | None:
    """Recupera el resumen persistido de un manual si existe."""

    return db.query(ManualSummary).filter(ManualSummary.manual_id == manual_id).first()


def upsert(
    db: Session,
    *,
    manual_id: int,
    llm_summary: LLMManualSummary,
    rag_index_version: int,
    rag_last_indexed_at,
    summary_version: int,
) -> ManualSummary:
    """Crea o actualiza el resumen canónico persistido de un manual."""

    summary = get_by_manual_id(db, manual_id)
    if summary is None:
        summary = ManualSummary(manual_id=manual_id)
        db.add(summary)

    summary.summary = llm_summary.summary
    summary.objective = llm_summary.objective
    summary.setup = llm_summary.setup
    summary.turn_flow = llm_summary.turn_flow
    summary.scoring_or_win_condition = llm_summary.scoring_or_win_condition
    summary.important_rules = list(llm_summary.important_rules)
    summary.ambiguities_or_missing_info = list(llm_summary.ambiguities_or_missing_info)
    summary.rag_index_version = rag_index_version
    summary.rag_last_indexed_at = rag_last_indexed_at
    summary.summary_version = summary_version

    db.flush()
    return summary
