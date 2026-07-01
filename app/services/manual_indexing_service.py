from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol, Sequence

from sqlalchemy.orm import Session

from app.models.manual import Manual, ManualRagStatus, ManualStatus
from app.models.manual_chunk import ManualChunk
from app.models.manual_page import ManualPage
from app.services.chunking_service import ChunkDTO, ChunkerService
from app.services.vector_store_service import ChunkMetadata, VectorChunk, VectorStoreService
from app.services import manual_chunks_repo, manual_pages_repo, manual_repo
from app.core.config import settings


class EmbeddingServiceProtocol(Protocol):
    """Contrato mínimo esperado del servicio real de embeddings."""

    # Contrato para embeber documentos
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        ...

    # Contrato para embeber consultas
    def embed_query(self, text: str) -> list[float]:
        ...

@dataclass(slots=True)
class ManualIndexingConfig:
    """Configuración del pipeline de indexación.
    
    Attributes:
        rag_index_version: número de versión del índice RAG. Incrementar para forzar reindexados completos.
        embedding_model: nombre del modelo de embeddings a usar. Se guarda en metadata para trazabilidad y debugging.
        embedding_batch_size: tamaño de batch para generación de embeddings, para balancear velocidad y uso de memoria.
        vector_upsert_batch_size: tamaño de batch para upsert en el vector store, para balancear velocidad y uso de memoria.
        require_ocr_completed: si True, solo permitirá indexar manuales que hayan completado el proceso de OCR, para evitar indexar contenido no procesado.
    """

    rag_index_version: int = 1
    embedding_model: str = settings.EMBEDDING_MODEL_NAME
    embedding_batch_size: int = 64
    vector_upsert_batch_size: int = 64
    require_ocr_completed: bool = True


@dataclass(slots=True)
class ChunkDraft:
    """Representación interna de un chunk listo para persistir e indexar.
    
    Attributes:
        vector_id: ID único y estable para este chunk, usado en el vector store.
        manual_id: ID del manual al que pertenece el chunk.
        page_id: ID de la página de origen del chunk.
        page_number: número de página de origen, para referencia humana.
        chunk_index: índice del chunk dentro de su página, para referencia humana.
        text: contenido textual del chunk.
        language: idioma del chunk.
        start_offset: desplazamiento inicial en caracteres desde el inicio de la página.
        end_offset: desplazamiento final en caracteres desde el inicio de la página.
        char_count: número de caracteres en el chunk.
        token_count: número de tokens en el chunk.
        metadata: metadatos adicionales del chunk.
    """

    vector_id: str
    manual_id: int
    page_id: int
    page_number: int
    chunk_index: int
    text: str
    language: str | None
    start_offset: int
    end_offset: int
    char_count: int
    token_count: int
    metadata: ChunkMetadata


@dataclass(slots=True)
class ChunkingPreview:
    """Resultado de un chunking sin efectos laterales. Utilizado para validar la calidad del chunking antes de persistir o indexar nada.

    Atributtes:
        manual_id: ID del manual chunkeado.
        total_pages: número total de páginas indexables que se han chunkeado.
        total_chunks: número total de chunks resultantes del chunking.
        chunks: lista de ChunkDTO con información detallada de cada chunk generado, para inspección y debugging.
    """

    manual_id: int
    total_pages: int
    total_chunks: int
    chunks: list[ChunkDTO]


@dataclass(slots=True)
class ManualIndexingResult:
    """Resumen del resultado del orquestador. Utilizado para reportar el resultado final del proceso de indexación y para debugging.
    
    Atributtes:
        manual_id: ID del manual indexado.
        total_pages: número total de páginas indexables que se han chunkeado e indexado.
        total_chunks: número total de chunks resultantes del chunking e indexación. 
        rag_status: estado RAG final del manual después del proceso.
        rag_index_version: versión del índice RAG aplicado a este manual, para trazabilidad.
        embeddings_generated: indica si se generaron embeddings en este proceso, para diferenciar entre un indexado completo y un sync_chunks_only.
    """

    manual_id: int
    total_pages: int
    total_chunks: int
    rag_status: ManualRagStatus
    rag_index_version: int | None
    embeddings_generated: bool


class ManualIndexingService:
    """
    Orquesta el pipeline RAG del manual.

    Responsabilidades:
    - leer páginas indexables
    - chunkear el clean_text por página
    - persistir manual_chunks en PostgreSQL
    - actualizar el estado RAG del manual

    No asume responsabilidades que ya pertenecen a otros servicios:
    - ChunkerService decide cómo se hacen los chunks
    - VectorStoreService decide cómo se guardan/consultan vectores
    - EmbeddingService real decide cómo se generan embeddings
    """

    def __init__(
        self,
        *,
        chunker_service: ChunkerService | None = None,
        vector_store_service: VectorStoreService | None = None,
        embedding_service: EmbeddingServiceProtocol | None = None,
        config: ManualIndexingConfig | None = None,
    ) -> None:
        self.chunker_service = chunker_service or ChunkerService()
        self.vector_store_service = vector_store_service or VectorStoreService()
        self.embedding_service = embedding_service
        self.config = config or ManualIndexingConfig()

    def preview_manual_chunking(self, db: Session, manual_id: int) -> ChunkingPreview:
        """Devuelve el resultado del chunking sin tocar BD ni Chroma.
        
        Args:
            db: sesión de SQLAlchemy para acceder a la base de datos.
            manual_id: ID del manual a chunquear.
        
        Returns:
            ChunkingPreview: resultado del chunking sin efectos laterales.
        """
        manual = manual_repo.get_by_id(db, manual_id)
        if manual is None:
            raise ValueError(f"No existe el manual con id={manual_id}.")
        
        pages = self._get_indexable_pages(db, manual)
        chunks = self.chunker_service.chunk_pages(pages)

        return ChunkingPreview(
            manual_id=manual.id,
            total_pages=len(pages),
            total_chunks=len(chunks),
            chunks=chunks,
        )

    def sync_chunks_only(self, db: Session, manual_id: int) -> ManualIndexingResult:
        """
        Regenera y persiste manual_chunks, pero no genera embeddings ni toca Chroma.
        
        Args:
            db: sesión de SQLAlchemy para acceder a la base de datos.
            manual_id: ID del manual a reindexar.

        Returns:
            ManualIndexingResult: resumen del resultado del proceso de sincronización de chunks.
        """
        manual = manual_repo.get_by_id(db, manual_id)
        if manual is None:
            raise ValueError(f"No existe el manual con id={manual_id}.")
        
        manual_repo.set_rag_not_started(manual)
        db.commit()
        db.refresh(manual)

        try:
            draft_chunks = self._build_chunk_drafts(db, manual)
            self._replace_sql_chunks(
                db=db,
                manual=manual,
                draft_chunks=draft_chunks,
                embedding_model=None,
            )
            manual_repo.set_rag_indexing(manual)
            db.commit()
            db.refresh(manual)

            return ManualIndexingResult(
                manual_id=manual.id,
                total_pages=len({chunk.page_id for chunk in draft_chunks}),
                total_chunks=len(draft_chunks),
                rag_status=manual.rag_status,
                rag_index_version=manual.rag_index_version,
                embeddings_generated=False,
            )
        except Exception as exc:
            db.rollback()
            manual_repo.set_rag_error(db, manual_id, exc)
            db.commit()
            raise

    def index_manual(self, db: Session, manual_id: int) -> ManualIndexingResult:
        """Pipeline completo: chunking + persistencia SQL + embeddings + sincronización vectorial."""
        if self.embedding_service is None:
            raise ValueError(
                "No se ha configurado embedding_service. "
                "Usa sync_chunks_only() para probar chunking o inyecta el servicio de embeddings."
            )

        manual = manual_repo.get_by_id(db, manual_id)
        if manual is None:
            raise ValueError(f"No existe el manual con id={manual_id}.")
        
        manual_repo.set_rag_indexing(manual)
        db.commit()
        db.refresh(manual)

        try:
            draft_chunks = self._build_chunk_drafts(db, manual)

            # Primero persistimos la nueva verdad en SQL.
            self._replace_sql_chunks(
                db=db,
                manual=manual,
                draft_chunks=draft_chunks,
                embedding_model=self.config.embedding_model,
            )

            # Después sincronizamos el índice vectorial, que es derivado de manual_chunks.
            self._sync_vector_store(
                manual_id=manual.id,
                draft_chunks=draft_chunks,
            )

            manual_repo.set_rag_ready(manual, self.config.rag_index_version)
            db.commit()
            db.refresh(manual)

            return ManualIndexingResult(
                manual_id=manual.id,
                total_pages=len({chunk.page_id for chunk in draft_chunks}),
                total_chunks=len(draft_chunks),
                rag_status=manual.rag_status,
                rag_index_version=manual.rag_index_version,
                embeddings_generated=True,
            )
        except Exception as exc:
            db.rollback()
            manual_repo.set_rag_error(db, manual_id, exc)
            db.commit()
            raise

    def _get_indexable_pages(self, db: Session, manual: Manual) -> list[ManualPage]:
        """
        Obtiene las páginas indexables de un manual.
        
        Args:
            db: sesión de SQLAlchemy para acceder a la base de datos.
            manual: instancia del manual del que obtener páginas.

        Returns:
            list[ManualPage]: lista de páginas indexables.

        Raises:
            ValueError: si el manual no está en un estado adecuado para indexar o si no hay páginas con clean_text para indexar.
        """
        if self.config.require_ocr_completed and manual.status not in {ManualStatus.OCR_COMPLETED, ManualStatus.READY}:
            raise ValueError(
                f"El manual {manual.id} no está listo para indexarse: status actual={manual.status.value}."
            )

        pages = manual_pages_repo.list_by_manual_id(db, manual.id)

        indexable_pages = [
            page
            for page in pages
            if page.clean_text is not None and page.clean_text.strip()
        ]

        if not indexable_pages:
            raise ValueError(
                f"El manual {manual.id} no tiene páginas con clean_text para indexar."
            )

        return indexable_pages

    def _build_chunk_drafts(self, db: Session, manual: Manual) -> list[ChunkDraft]:
        """
        Construye los borradores de chunks para un manual.

        Args:
            db: sesión de SQLAlchemy para acceder a la base de datos.
            manual: instancia del manual para el que construir los borradores de chunks.

        Returns:
            list[ChunkDraft]: lista de borradores de chunks listos para persistir e indexar.
        
        """
        pages = self._get_indexable_pages(db, manual)
        page_by_id = {page.id: page for page in pages}
        chunk_dtos = self.chunker_service.chunk_pages(pages)

        if not chunk_dtos:
            raise ValueError(
                f"El manual {manual.id} no produjo ningún chunk tras el chunking."
            )

        draft_chunks: list[ChunkDraft] = []

        for dto in chunk_dtos:
            page = page_by_id[dto.page_id]
            vector_id = self._build_vector_id(
                manual_id=dto.manual_id,
                page_number=dto.page_number,
                chunk_index=dto.chunk_index,
            )
            metadata = self._build_vector_metadata(manual=manual, page=page, chunk=dto)

            draft_chunks.append(
                ChunkDraft(
                    vector_id=vector_id,
                    manual_id=dto.manual_id,
                    page_id=dto.page_id,
                    page_number=dto.page_number,
                    chunk_index=dto.chunk_index,
                    text=dto.text,
                    language=manual.language,
                    start_offset=dto.start_offset,
                    end_offset=dto.end_offset,
                    char_count=dto.char_count,
                    token_count=dto.token_count,
                    metadata=metadata,
                )
            )

        return draft_chunks

    def _replace_sql_chunks(
        self,
        *,
        db: Session,
        manual: Manual,
        draft_chunks: Sequence[ChunkDraft],
        embedding_model: str | None,
    ) -> None:
        """
        Reemplaza los manual_chunks de un manual por los borradores dados. Operación destructiva e irreversible.
        
        Args:
            db: sesión de SQLAlchemy para acceder a la base de datos.
            manual: instancia del manual cuyos chunks se van a reemplazar.
            draft_chunks: secuencia de borradores de chunks que reemplazarán a los existentes. 
            embedding_model: nombre del modelo de embeddings usado para generar estos chunks, para guardar en metadata. Puede ser None si no se generaron embeddings (ej. sync_chunks_only).
        """
        manual_chunks_repo.delete_by_manual_id(db, manual.id)

        for chunk in draft_chunks:
            db.add(
                ManualChunk(
                    manual_id=chunk.manual_id,
                    page_id=chunk.page_id,
                    page_number=chunk.page_number,
                    chunk_index=chunk.chunk_index,
                    text=chunk.text,
                    language=chunk.language,
                    start_offset=chunk.start_offset,
                    end_offset=chunk.end_offset,
                    embedding_model=embedding_model,
                    rag_index_version=self.config.rag_index_version,
                    vector_id=chunk.vector_id,
                    char_count=chunk.char_count,
                    token_count=chunk.token_count,
                )
            )

        manual.rag_index_version = self.config.rag_index_version
        db.flush()  # Asegura que los cambios se envíen a la base de datos para evitar problemas de concurrencia con el vector store. El commit se hará después de actualizar el estado del manual.

    def _build_vector_metadata(
        self,
        *,
        manual: Manual,
        page: ManualPage,
        chunk: ChunkDTO,
    ) -> ChunkMetadata:
        """
        Construye los metadatos para un chunk a guardar en el vector store, combinando información del manual, la página y el chunk.
        
        Args:
            manual: instancia del manual al que pertenece el chunk.
            page: instancia de la página de origen del chunk.
            chunk: DTO del chunk con información detallada del chunk.

        Returns:
            ChunkMetadata: metadatos combinados para el chunk, listos para guardar en el vector store.
        """
        return ChunkMetadata(
            manual_id=chunk.manual_id,
            page_id=chunk.page_id,
            page_number=chunk.page_number,
            chunk_index=chunk.chunk_index,
            rag_index_version=self.config.rag_index_version,
            embedding_model=self.config.embedding_model,
            extra={
                "language": manual.language or "",
                "manual_title": manual.title or "",
                "image_path": page.image_path or "",
                "start_offset": chunk.start_offset,
                "end_offset": chunk.end_offset,
                "char_count": chunk.char_count,
                "token_count": chunk.token_count,
            },
        )

    def _build_vector_id(self, *, manual_id: int, page_number: int, chunk_index: int) -> str:
        """
        Construye un ID único y estable para un chunk, basado en su manual, página y posición dentro de la página. Este ID se usará en el vector store para identificar el chunk.

        Args:
            manual_id: ID del manual al que pertenece el chunk.
            page_number: número de página de origen del chunk.
            chunk_index: índice del chunk dentro de su página.

        Returns:
            str: ID único y estable para el chunk, con formato "manual:{manual_id}:page:{page_number}:chunk:{chunk_index}".
        
        """
        # ID estable por manual/página/chunk. Esto hace que los reindexados sean idempotentes
        # para los chunks que sigan existiendo y reduce trabajo innecesario en Chroma.
        return f"manual:{manual_id}:page:{page_number}:chunk:{chunk_index}"
    
    def _sync_vector_store(
        self,
        *,
        manual_id: int,
        draft_chunks: Sequence[ChunkDraft],
    ) -> None:
        """
        Sincroniza el almacén vectorial con los chunks del manual. Esto implica construir los VectorChunk a partir de los borradores, eliminar los chunks antiguos del manual en el vector store y upsertar los nuevos chunks.

        Args:
            manual_id: ID del manual cuyos chunks se van a sincronizar en el vector store.
            draft_chunks: secuencia de borradores de chunks que se van a convertir en VectorChunk y upsertar en el vector store.
        """
        vector_chunks = self._build_vector_chunks(draft_chunks)
        self.vector_store_service.delete_manual_chunks(manual_id)
        self._upsert_vector_batches(vector_chunks)

    def _build_vector_chunks(self, draft_chunks: Sequence[ChunkDraft]) -> list[VectorChunk]:
        """
        Construye los VectorChunk a partir de los borradores de chunks, generando embeddings para cada uno.

        Args:
            draft_chunks: secuencia de borradores de chunks a convertir en VectorChunk.

        Returns:
            list[VectorChunk]: lista de VectorChunk construidos a partir de los borradores, con embeddings generados.
        
        """
        texts = [chunk.text for chunk in draft_chunks]
        embeddings = self._embed_documents(texts)

        if len(embeddings) != len(draft_chunks):
            raise ValueError(
                "El servicio de embeddings devolvió un número de embeddings distinto "
                "al número de textos enviados."
            )

        vector_chunks: list[VectorChunk] = []
        for draft, embedding in zip(draft_chunks, embeddings):
            vector_chunks.append(
                VectorChunk(
                    vector_id=draft.vector_id,
                    text=draft.text,
                    embedding=embedding,
                    metadata=draft.metadata,
                )
            )
        return vector_chunks

    def _embed_documents(self, texts: list[str]) -> list[list[float]]:
        """
        Genera embeddings para una lista de textos utilizando el servicio de embeddings configurado.

        Args:
            texts: lista de textos para los cuales generar embeddings.

        Returns:
            list[list[float]]: lista de embeddings generados, en el mismo orden que los textos de entrada.
        
        
        """
        if self.embedding_service is None:
            raise ValueError("No hay embedding_service configurado.")

        all_embeddings: list[list[float]] = []
        batch_size = self.config.embedding_batch_size

        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            all_embeddings.extend(self.embedding_service.embed_documents(batch))

        return all_embeddings

    def _upsert_vector_batches(self, vector_chunks: Sequence[VectorChunk]) -> None:
        """
        Actualiza el vector store con los VectorChunk dados, en batches para optimizar rendimiento y uso de memoria.

        Args:
            vector_chunks: secuencia de VectorChunk a upsertar en el vector store.
        """
        batch_size = self.config.vector_upsert_batch_size
        for start in range(0, len(vector_chunks), batch_size):
            batch = list(vector_chunks[start : start + batch_size])
            self.vector_store_service.upsert_chunks(batch)
