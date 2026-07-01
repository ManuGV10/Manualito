from pydantic import BaseModel, Field


class SearchDebugResultItemRead(BaseModel):
    """
    Esquema para representar un item de resultado de búsqueda semántica en un manual.

    Attributes:
        vector_id (str): ID del vector asociado al chunk.
        text (str): Texto del chunk recuperado.
        distance (float | None): Distancia del chunk al vector de consulta.
        manual_id (int): ID del manual al que pertenece el chunk.
        page_id (int): ID de la página de la que se extrajo el chunk.
        page_number (int): Número de página de la que se extrajo el chunk.
        chunk_index (int): Índice del chunk dentro de la página.
        rag_index_version (int | None): Versión del índice RAG al que pertenece el chunk.
        embedding_model (str | None): Nombre del modelo de embedding utilizado para indexar el chunk.
        language (str | None): Idioma del texto del chunk.
        manual_title (str | None): Título del manual al que pertenece el chunk.
        image_path (str | None): Ruta de la imagen de la página de la que se extrajo el chunk, si está disponible.
        start_offset (int | None): Posición de inicio del chunk dentro del texto completo de la página.
        end_offset (int | None): Posición de fin del chunk dentro del texto completo de la página.
        char_count (int | None): Número de caracteres del chunk.
        token_count (int | None): Número de tokens del chunk.
    """

    vector_id: str
    text: str
    distance: float | None = None

    manual_id: int
    page_id: int
    page_number: int
    chunk_index: int
    rag_index_version: int | None = None
    embedding_model: str | None = None

    language: str | None = None
    manual_title: str | None = None
    image_path: str | None = None
    start_offset: int | None = None
    end_offset: int | None = None
    char_count: int | None = None
    token_count: int | None = None


class SearchDebugRead(BaseModel):
    """
    Esquema para representar los resultados de una búsqueda semántica en un manual, incluyendo detalles de cada chunk recuperado.

    Attributes:
        manual_id (int): ID del manual en el que se realizó la búsqueda.
        query (str): Texto de la consulta realizada por el usuario.
        top_k (int): Número de resultados más cercanos recuperados.
        results (list[SearchDebugResultItemRead]): Lista de items que representan cada chunk recuperado, con detalles como texto, distancia, metadatos, etc.
    """
    manual_id: int
    query: str
    top_k: int = Field(ge=1)
    results: list[SearchDebugResultItemRead]