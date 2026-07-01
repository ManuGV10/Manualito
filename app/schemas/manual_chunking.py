"""Esquemas Pydantic para lo relacionado con el endpoint de debug del chunking de los manuales."""

from pydantic import BaseModel


class ChunkPreviewItemRead(BaseModel):
    """Representación de un chunk individual para la vista previa del chunking manual.

    Attributes:
        manual_id: ID del manual al que pertenece el chunk.
        page_id: ID de la página de la que se extrajo el chunk.
        page_number: Número de página (1-based) de la que se extrajo el chunk
        chunk_index: Índice del chunk dentro de la página (0-based).
        text: Texto del chunk.
        start_offset: Posición de inicio del chunk dentro del texto completo de la página.
        end_offset: Posición de fin del chunk dentro del texto completo de la página.
        char_count: Número de caracteres en el chunk.
        token_count: Número de tokens en el chunk según el tokenizador utilizado.
    """
    manual_id: int
    page_id: int
    page_number: int
    chunk_index: int
    text: str
    start_offset: int
    end_offset: int
    char_count: int
    token_count: int


class ChunkingPreviewRead(BaseModel):
    """Representación para el preview de los chunks de un manual. Sin ser insertados en la base de datos, solo mostrando el resultado del proceso de chunking.

    Attributes:
        manual_id: ID del manual al que pertenecen los chunks.
        total_pages: Número total de páginas detectadas en el manual.
        total_chunks: Número total de chunks generados para el manual.
        chunks: Lista de chunks generados con su información detallada.
    """
    manual_id: int
    total_pages: int
    total_chunks: int
    chunks: list[ChunkPreviewItemRead]


class SyncChunksRead(BaseModel):
    """Representación para la inserción de chunks en la base de datos y sincronización con el índice RAG, mostrando el resultado del proceso, pero sin producirse aún el embedding de los chunks.

    Attributes:
        manual_id: ID del manual al que pertenecen los chunks.
        total_pages: Número total de páginas detectadas en el manual.
        total_chunks: Número total de chunks generados para el manual.
        rag_status: Estado del proceso de sincronización con el índice RAG
        rag_index_version: Versión del índice RAG después de la sincronización (al ser una preview, será siempre 1).
        embeddings_generated: Indica si se han generado los embeddings para los chunks sincronizados (en esta preview, siempre será False).
    """
    manual_id: int
    total_pages: int
    total_chunks: int
    rag_status: str
    rag_index_version: int | None
    embeddings_generated: bool