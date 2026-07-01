"""Endpoints de depuración para el proceso de chunking manual."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services.manual_indexing_service import ManualIndexingService
from app.schemas.manual_chunking import ChunkPreviewItemRead, ChunkingPreviewRead, SyncChunksRead
from app.services.auth_dependencies import get_current_user
from app.services.manual_access_service import ensure_manual_owner
from app.services.guest_session_service import SessionActor

router = APIRouter(prefix="/manuals/{manual_id}/chunking_debug", tags=["manual-chunking-debug"])
db_dependency = Annotated[Session, Depends(get_db)]
current_user_dependency = Annotated[User, Depends(get_current_user)]


def _map_chunk_to_read(chunk) -> ChunkPreviewItemRead:
    return ChunkPreviewItemRead(
        manual_id=chunk.manual_id,
        page_id=chunk.page_id,
        page_number=chunk.page_number,
        chunk_index=chunk.chunk_index,
        text=chunk.text,
        start_offset=chunk.start_offset,
        end_offset=chunk.end_offset,
        char_count=chunk.char_count,
        token_count=chunk.token_count,
    )


@router.get("/", response_model=ChunkingPreviewRead)
def preview_manual_chunking(manual_id: int, db: db_dependency, current_user: current_user_dependency):
    service = ManualIndexingService()

    try:
        ensure_manual_owner(db, manual_id, SessionActor(user=current_user))
        result = service.preview_manual_chunking(db, manual_id)

        return ChunkingPreviewRead(
            manual_id=result.manual_id,
            total_pages=result.total_pages,
            total_chunks=result.total_chunks,
            chunks=[_map_chunk_to_read(chunk) for chunk in result.chunks],
        )

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"{str(exc)}")


@router.post("/", response_model=SyncChunksRead)
def sync_chunks_only(manual_id: int, db: db_dependency, current_user: current_user_dependency):
    service = ManualIndexingService()

    try:
        ensure_manual_owner(db, manual_id, SessionActor(user=current_user))
        result = service.sync_chunks_only(db, manual_id)

        return SyncChunksRead(
            manual_id=result.manual_id,
            total_pages=result.total_pages,
            total_chunks=result.total_chunks,
            rag_status=result.rag_status.value,
            rag_index_version=result.rag_index_version,
            embeddings_generated=result.embeddings_generated,
        )

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"{str(exc)}")
