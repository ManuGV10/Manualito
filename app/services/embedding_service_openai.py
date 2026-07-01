"Servicio de embeddings utilizando OpenAI. Proporciona una interfaz para generar embeddings a partir de textos, con opciones de configuración para el modelo y las dimensiones del embedding."

from dataclasses import dataclass, field
from openai import OpenAI


@dataclass(slots=True)
class OpenAIEmbeddingService:
    model: str = "text-embedding-3-small"
    dimensions: int | None = None
    _client: OpenAI = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._client = OpenAI()

    @staticmethod
    def _clean_text(text: str) -> str:
        cleaned = text.replace("\n", " ").strip()
        if not cleaned:
            raise ValueError("El texto no puede estar vacío para generar embeddings.")
        return cleaned

    def _create_embeddings(self, inputs: list[str]) -> list[list[float]]:
        cleaned_inputs = [self._clean_text(text) for text in inputs]

        payload = {
            "model": self.model,
            "input": cleaned_inputs,
        }
        if self.dimensions is not None:
            payload["dimensions"] = self.dimensions

        response = self._client.embeddings.create(**payload)

        data = sorted(response.data, key=lambda item: item.index)
        return [item.embedding for item in data]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return self._create_embeddings(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._create_embeddings([text])[0]