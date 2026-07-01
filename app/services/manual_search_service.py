from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.services import manual_repo
from app.services.embedding_service_local import LocalE5EmbeddingService
from app.services.vector_store_service import QueryResultChunk, VectorStoreService


class ManualSearchService:
    """Servicio de búsqueda semántica sobre los chunks indexados de un manual."""

    def __init__(
        self,
        *,
        embedding_service: LocalE5EmbeddingService | None = None,
        vector_store_service: VectorStoreService | None = None,
    ) -> None:
        self.embedding_service = embedding_service
        self.vector_store_service = vector_store_service or VectorStoreService()

    def _get_embedding_service(self) -> LocalE5EmbeddingService:
        if self.embedding_service is None:
            self.embedding_service = LocalE5EmbeddingService()
        return self.embedding_service

    def search_manual(
        self,
        db: Session,
        *,
        manual_id: int,
        query: str,
        top_k: int = 5,
    ) -> list[QueryResultChunk]:
        manual = manual_repo.get_by_id(db, manual_id)
        if manual is None:
            raise HTTPException(status_code=404, detail="Manual no encontrado.")

        if not query.strip():
            raise HTTPException(status_code=400, detail="La query no puede estar vacía.")

        query_embedding = self._get_embedding_service().embed_query(query)

        return self.vector_store_service.query_chunks(
            query_embedding=query_embedding,
            top_k=top_k,
            manual_id=manual_id,
        )
