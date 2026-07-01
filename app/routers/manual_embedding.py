"Endpoint de prueba para comrprobar si el piepeline RAG está funcionando correctamente."

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.schemas.manual_search import SearchDebugRead, SearchDebugResultItemRead
from app.services.auth_dependencies import get_current_user
from app.services.manual_access_service import ensure_manual_owner
from app.services.guest_session_service import SessionActor
from app.services.manual_search_service import ManualSearchService

router = APIRouter(prefix="/manuals/{manual_id}/embedding_debug", tags=["manual-embedding-debug"])
db_dependency = Annotated[Session, Depends(get_db)]
current_user_dependency = Annotated[User, Depends(get_current_user)]

search_service = ManualSearchService()


@router.get("/debug", response_model=SearchDebugRead)
def search_manual_debug(
    manual_id: int,
    current_user: current_user_dependency,
    db: db_dependency,
    q: str = Query(..., min_length=1, description="Pregunta o consulta del usuario"),
    top_k: int = Query(5, ge=1, le=20),
):
    """Recupera los chunks más cercanos para una pregunta sin pasar aún por un LLM."""
    ensure_manual_owner(db, manual_id, SessionActor(user=current_user))
    results = search_service.search_manual(
        db,
        manual_id=manual_id,
        query=q,
        top_k=top_k,
    )

    serialized_results: list[SearchDebugResultItemRead] = []

    for item in results:
        extra = item.metadata.extra or {}

        serialized_results.append(
            SearchDebugResultItemRead(
                vector_id=item.vector_id,
                text=item.text,
                distance=item.distance,
                manual_id=item.metadata.manual_id,
                page_id=item.metadata.page_id,
                page_number=item.metadata.page_number,
                chunk_index=item.metadata.chunk_index,
                rag_index_version=item.metadata.rag_index_version,
                embedding_model=item.metadata.embedding_model,
                language=extra.get("language"),
                manual_title=extra.get("manual_title"),
                image_path=extra.get("image_path"),
                start_offset=extra.get("start_offset"),
                end_offset=extra.get("end_offset"),
                char_count=extra.get("char_count"),
                token_count=extra.get("token_count"),
            )
        )

    return SearchDebugRead(
        manual_id=manual_id,
        query=q,
        top_k=top_k,
        results=serialized_results,
    )

