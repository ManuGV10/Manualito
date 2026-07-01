"Repositorio de acceso para chunks de manuales."

from sqlalchemy.orm import Session

from app.models.manual_chunk import ManualChunk

def delete_by_manual_id(db: Session, manual_id: int) -> None:
    """Elimina todos los chunks asociados a un manual."""
    db.query(ManualChunk).filter(ManualChunk.manual_id == manual_id).delete(synchronize_session=False)

def list_vector_ids_by_manual_id(db: Session, manual_id: int) -> set[str]:
    """
    Devuelve los vector_id existentes para un manual.
    """
    rows = (
        db.query(ManualChunk.vector_id)
        .filter(ManualChunk.manual_id == manual_id)
        .all()
    )
    return {row[0] for row in rows if row[0]}

def list_by_manual_id(db: Session, manual_id: int) -> list[ManualChunk]:
    """Lista los chunks de un manual ordenados por página e índice."""
    return (
        db.query(ManualChunk)
        .filter(ManualChunk.manual_id == manual_id)
        .order_by(ManualChunk.page_number.asc(), ManualChunk.chunk_index.asc())
        .all()
    )
    