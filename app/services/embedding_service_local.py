import io
import logging
import os
from contextlib import redirect_stderr, redirect_stdout
from sentence_transformers import SentenceTransformer
from transformers import modeling_utils as hf_modeling_utils
from transformers.utils import loading_report as hf_loading_report

from app.core.config import settings


class LocalE5EmbeddingService:
    """
    Servicio de embeddings utilizando el modelo multilingual-e5-small de Hugging Face.

    El modelo es multilingue y sirve para textos y consultas en espanol, gallego e ingles.
    """

    def __init__(self) -> None:
        self.model_name = settings.EMBEDDING_MODEL_NAME
        self.model_path = settings.EMBEDDING_MODEL_PATH
        self.device = settings.EMBEDDING_DEVICE
        self.normalize_embeddings = True
        self.batch_size = 32

        model_source = self.model_path or self.model_name
        cache_dir = settings.SENTENCE_TRANSFORMERS_HOME or settings.HF_HUB_CACHE or settings.HF_HOME

        self.model = self._load_model(
            model_source=model_source,
            cache_dir=cache_dir,
        )

    def _load_model(self, *, model_source: str, cache_dir: str | None) -> SentenceTransformer:
        # Priorizamos el cache local para evitar llamadas innecesarias al HF Hub
        # y para no ensuciar el arranque con avisos benignos si el modelo ya existe.
        local_first = True
        if self.model_path:
            local_first = True

        load_attempts = [local_first, False] if not self.model_path else [True]
        last_error: Exception | None = None

        for local_files_only in load_attempts:
            try:
                loading_report_logger = logging.getLogger("transformers.utils.loading_report")
                previous_level = loading_report_logger.level
                original_loading_report = hf_loading_report.log_state_dict_report
                original_modeling_utils_loading_report = hf_modeling_utils.log_state_dict_report
                previous_hf_hub_offline = os.environ.get("HF_HUB_OFFLINE")
                previous_transformers_offline = os.environ.get("TRANSFORMERS_OFFLINE")
                loading_report_logger.setLevel(logging.ERROR)
                no_op_loading_report = lambda *args, **kwargs: None
                hf_loading_report.log_state_dict_report = no_op_loading_report
                hf_modeling_utils.log_state_dict_report = no_op_loading_report
                if local_files_only:
                    os.environ["HF_HUB_OFFLINE"] = "1"
                    os.environ["TRANSFORMERS_OFFLINE"] = "1"
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    return SentenceTransformer(
                        model_source,
                        device=self.device,
                        cache_folder=cache_dir,
                        local_files_only=local_files_only,
                    )
            except OSError as exc:
                last_error = exc
                if local_files_only:
                    continue
                raise
            finally:
                hf_loading_report.log_state_dict_report = original_loading_report
                hf_modeling_utils.log_state_dict_report = original_modeling_utils_loading_report
                loading_report_logger.setLevel(previous_level)
                if previous_hf_hub_offline is None:
                    os.environ.pop("HF_HUB_OFFLINE", None)
                else:
                    os.environ["HF_HUB_OFFLINE"] = previous_hf_hub_offline
                if previous_transformers_offline is None:
                    os.environ.pop("TRANSFORMERS_OFFLINE", None)
                else:
                    os.environ["TRANSFORMERS_OFFLINE"] = previous_transformers_offline

        if last_error is not None:
            raise last_error

        raise RuntimeError("No se pudo cargar el modelo de embeddings.")

    @staticmethod
    def _clean_text(text: str) -> str:
        cleaned = text.replace("\n", " ").strip()
        if not cleaned:
            raise ValueError("El texto no puede estar vacío.")
        return cleaned

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """
        Genera embeddings para una lista de textos utilizando el modelo SentenceTransformer.

        Arguments:
            texts (list[str]): Lista de textos para los cuales se generarán los embeddings.

        Returns:
            list[list[float]]: Lista de embeddings correspondientes a cada texto de entrada.
        
        """
        if not texts:
            return []

        prepared = [f"passage: {self._clean_text(text)}" for text in texts]

        vectors = self.model.encode(
            prepared,
            batch_size=self.batch_size,
            normalize_embeddings=self.normalize_embeddings,
            convert_to_numpy=True,
        )
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        """
        Genera un embedding para una consulta utilizando el modelo SentenceTransformer.
        
        Arguments:
            text (str): Texto de la consulta para el cual se generará el embedding.

        Returns:
            list[float]: Embedding correspondiente al texto de la consulta.
        """
        prepared = f"query: {self._clean_text(text)}"

        vector = self.model.encode(
            prepared,
            batch_size=1,
            normalize_embeddings=self.normalize_embeddings,
            convert_to_numpy=True,
        )
        return vector.tolist()
