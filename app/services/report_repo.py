"""Acceso SQL para reportes básicos de respuestas."""

from sqlalchemy.orm import Session

from app.models.manual_answer_report import ManualAnswerReport


def create(
    db: Session,
    *,
    history_entry_id: int,
    user_id: int,
    manual_id: int,
    reason: str,
    details: str | None,
) -> ManualAnswerReport:
    """Crea un reporte básico sobre una respuesta persistida en historial."""

    report = ManualAnswerReport(
        history_entry_id=history_entry_id,
        user_id=user_id,
        manual_id=manual_id,
        reason=reason,
        details=details,
    )
    db.add(report)
    db.flush()
    return report
