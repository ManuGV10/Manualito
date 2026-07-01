"Servicio para gestionar la inserción y consulta de vectores en ChromaDB, con metadatos normalizados y tipados."

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
import chromadb
from chromadb.api.models.Collection import Collection
from app.core.config import settings

@dataclass(slots=True)
class ChunkMetadata:
    """Metadatos normalizados y tipados de un chunk.
    
    Attributes:
        manual_id: Identificador del manual al que pertenece el chunk.
        page_id: Identificador de la página de origen del chunk.
        page_number: Número de página de origen del chunk.
        chunk_index: Índice del chunk dentro de la página.
        rag_index_version: Versión del índice RAG al que pertenece el chunk.
        embedding_model: Nombre del modelo de embedding utilizado para generar el vector.
        extra: Cualquier otro metadato adicional relevante para el chunk.
    """
    manual_id: int | None = None
    page_id: int | None = None
    page_number: int | None = None
    chunk_index: int | None = None
    rag_index_version: int | None = None
    embedding_model: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

@dataclass(slots=True)
class VectorChunk:
    """Representa un chunk ya preparado para insertar en la base de datos vectorial ChromaDB.
    
    Attributes:
        vector_id: Identificador único del vector.
        text: Texto original del chunk.
        embedding: Lista de floats representando el vector de características.
        metadata: Metadatos auxiliares para trazabilidad y filtrado.
    """

    vector_id: str
    text: str
    embedding: list[float]
    metadata: ChunkMetadata

@dataclass(slots=True)
class QueryResultChunk:
    """Resultado normalizado de una consulta a ChromaDB.
    
    Attributes:
        vector_id: Identificador único del vector consultado.
        text: Texto original del chunk consultado.
        distance: Distancia de similitud entre el vector de consulta y el vector del chunk.
        metadata: Metadatos asociados al chunk consultado.
    
    """
    vector_id: str
    text: str
    distance: float | None
    metadata: ChunkMetadata

class VectorStoreService:
    """Servicio para gestionar la inserción y consulta de vectores en ChromaDB.
    
    Args:
        chroma_path: Ruta donde se almacenará la base de datos de ChromaDB.
        collection_name: Nombre de la colección única para almacenar los chunks de manuales.
    """

    def __init__(self, 
                chroma_path: str = settings.CHROMA_PATH, 
                collection_name: str = settings.CHROMA_COLLECTION_NAME):
        
        self._chroma_path = Path(chroma_path)
        self._collection_name = collection_name

        # Asegura que exista la carpeta de persistencia.
        self._chroma_path.mkdir(parents=True, exist_ok=True)

        # Cliente persistente de ChromaDB para gestionar la base de datos vectorial.
        self._client = chromadb.PersistentClient(path=str(self._chroma_path))

        self._collection = self.get_collection()

    def get_collection(self) -> Collection:
        """Devuelve la colección única de ChromaDB, creándola si no existe."""

        return self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"description": "Colección vectorial única para chunks de manuales",
                    "entity": "manual_chunks",       
            },
            configuration={
                "hnsw": {
                    "space": "cosine"
                }
            },
        )

    def upsert_chunks(self, chunks: list[VectorChunk]) -> None:
        """Inserta o actualiza un lote de chunks en la colección de ChromaDB.

        Args:
            chunks: Lista de `VectorChunk` a insertar o actualizar.
        """
        if not chunks:
            return

        ids: list[str] = []
        documents: list[str] = []
        embeddings: list[list[float]] = []
        metadatas: list[dict[str, Any]] = []

        for chunk in chunks:
            if not chunk.vector_id:
                raise ValueError("Cada chunk debe tener un vector_id único.")
            if not chunk.text:
                raise ValueError(f"El chunk '{chunk.vector_id}' no tiene text.")
            if not chunk.embedding:
                raise ValueError(f"El chunk '{chunk.vector_id}' no tiene embedding.")
            if not isinstance(chunk.metadata, ChunkMetadata):
                raise ValueError(f"El chunk '{chunk.vector_id}' tiene metadata no válida.")
            
            ids.append(chunk.vector_id)
            documents.append(chunk.text)
            embeddings.append(chunk.embedding)
            metadatas.append(self._metadata_to_chroma_dict(chunk.metadata))

        self._collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def query_chunks(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        manual_id: int | None = None,) -> list[QueryResultChunk]:
        """
        Consulta la colección de ChromaDB para encontrar los chunks más similares a un vector de consulta.

        Args:
            query_embedding: Vector de características para la consulta.
            top_k: Número de resultados más similares a devolver.
            manual_id: Si se proporciona, filtra los resultados para que solo correspondan a un manual específico.

        Returns:
            list[dict[str, Any]]: Lista de resultados con texto, metadatos y distancia.
        """

        if not query_embedding:
            raise ValueError("El vector de consulta no puede estar vacío.")
        
        if top_k <= 0:
            raise ValueError("top_k debe ser un entero positivo.")

        where_filters: dict[str, Any] | None = None
        if manual_id is not None:
            where_filters = {"manual_id": manual_id}    

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filters,
            include=["documents", "metadatas", "distances"]
        )

        ids = results.get("ids", [[]])
        documents = results.get("documents", [[]])
        metadatas = results.get("metadatas", [[]])
        distances = results.get("distances", [[]])

        # Se recupera la primera lista de resultados (correspondiente a la única consulta realizada) 
        first_ids = ids[0] if ids else []
        first_documents = documents[0] if documents else []
        first_metadatas = metadatas[0] if metadatas else []
        first_distances = distances[0] if distances else []

        normalized_results: list[dict[str, Any]] = []

        for idx, vector_id in enumerate(first_ids):
            raw_metadata = first_metadatas[idx] if idx < len(first_metadatas) else {}
            text = first_documents[idx] if idx < len(first_documents) else ""
            distance = first_distances[idx] if idx < len(first_distances) else None

            metadata  = ChunkMetadata(
                manual_id=raw_metadata.get("manual_id"),
                page_id=raw_metadata.get("page_id"),
                page_number=raw_metadata.get("page_number"),
                chunk_index=raw_metadata.get("chunk_index"),
                rag_index_version=raw_metadata.get("rag_index_version"),
                embedding_model=raw_metadata.get("embedding_model"),
                extra={
                    key: value for key, value in raw_metadata.items()
                    if key not in {
                        "manual_id",
                        "page_id",
                        "page_number",
                        "chunk_index", 
                        "rag_index_version",
                        "embedding_model",
                    }
                }
            )

            normalized_results.append(
                QueryResultChunk(
                    vector_id=vector_id,
                    text=text,
                    distance=distance,
                    metadata=metadata
                )
            )
        
        return normalized_results

    def delete_manual_chunks(self, manual_id: int) -> None:
        """Elimina todos los chunks asociados a un manual específico.

        Args:
            manual_id: Identificador del manual cuyos chunks se desean eliminar.
        """
        self._collection.delete(where={"manual_id": manual_id})

    def _metadata_to_chroma_dict(self, metadata: ChunkMetadata) -> dict[str, Any]:
        raw = asdict(metadata)
        extra = raw.pop("extra", {}) or {}
        return self._sanitize_metadata({**raw, **extra})

    # Método estática porque no depende del estado de la instancia
    @staticmethod
    def _sanitize_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
        """Normaliza metadatos para evitar problemas con tipos no serializables.

        Args:
            metadata: Diccionario de metadatos a validar.

        Returns:
            dict[str, Any]: Metadatos validados y normalizados.
        """

        sanitized: dict[str, Any] = {}

        for key, value in metadata.items():
            if isinstance(value, (str, int, float, bool)):
                sanitized[key] = value
            elif value is None:
                sanitized[key] = ""
            else:
                sanitized[key] = str(value)

        return sanitized
    
