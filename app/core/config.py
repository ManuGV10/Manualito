"""Configuración central de la aplicación.

Este módulo define y carga las variables de entorno usando Pydantic Settings.
"""

import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Representa la configuración global de la API.

    Attributes:
        DATABASE_URL: URL de conexión a base de datos.
        STORAGE_DIR: Directorio base para almacenar archivos de manuales.
        MAX_UPLOAD_FILES: Número máximo de archivos permitidos por subida.
        MAX_PDF_SIZE_MB: Tamaño máximo permitido para un PDF en MB.
        MAX_IMAGE_SIZE_MB: Tamaño máximo permitido para una imagen en MB.
        CHROMA_MODE: Modo de operación de ChromaDB.
        CHROMA_PATH: Ruta de almacenamiento de ChromaDB.
        CHROMA_COLLECTION_NAME: Nombre de la colección en ChromaDB.
        EMBEDDING_MODEL_NAME: Nombre del modelo de embedding a usar.
        EMBEDDING_MODEL_PATH: Ruta local del modelo de embedding (opcional).
        HF_HOME: Ruta local para cache de modelos Hugging Face (opcional).
        EMBEDDING_DEVICE: Dispositivo para inferencia de embeddings (opcional).
        HF_HUB_CACHE: Ruta local para cache de Hugging Face Hub (opcional).
        TRANSFORMERS_CACHE: Ruta local para cache de Transformers (opcional).
        SENTENCE_TRANSFORMERS_HOME: Ruta local para cache de Sentence Transformers (opcional).
    """

    DATABASE_URL: str
    STORAGE_DIR: str
    MAX_UPLOAD_FILES: int
    MAX_PDF_SIZE_MB: int
    MAX_IMAGE_SIZE_MB: int
    CHROMA_MODE: str
    CHROMA_PATH: str
    CHROMA_COLLECTION_NAME: str
    EMBEDDING_MODEL_NAME: str
    EMBEDDING_MODEL_PATH: str | None = None
    HF_HOME: str | None = None
    EMBEDDING_DEVICE: str | None = None
    HF_HUB_CACHE: str | None = None
    TRANSFORMERS_CACHE: str | None = None
    SENTENCE_TRANSFORMERS_HOME: str | None = None
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_FALLBACK_MODEL: str | None = "gemini-2.5-flash-lite"
    GEMINI_MAX_RETRIES: int = 2
    GEMINI_RETRY_INITIAL_DELAY_SECONDS: float = 1.0
    GEMINI_RETRY_MAX_DELAY_SECONDS: float = 4.0
    GOOGLE_CLOUD_PROJECT: str | None = None
    GOOGLE_CLOUD_LOCATION: str = "global"
    GOOGLE_APPLICATION_CREDENTIALS: str | None = None
    GOOGLE_TTS_ENDPOINT: str = "https://texttospeech.googleapis.com/v1/text:synthesize"
    TTS_PROVIDER_VERSION: int = 2
    TTS_AUDIO_ENCODING: str = "MP3"
    TTS_SPEAKING_RATE: float = 1.0
    TTS_VOICE_ES: str = "es-ES-Neural2-H"
    TTS_VOICE_GL: str = "gl-ES-Standard-A"
    TTS_VOICE_EN: str = "en-US-Neural2-F"
    TTS_ANSWER_MAX_CHARS: int = 6000
    AUTH_SECRET_KEY: str
    AUTH_ALGORITHM: str = "HS256"
    AUTH_ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080
    GUEST_SESSION_TTL_HOURS: int = 24
    MAX_GUEST_MANUALS: int = 2
    MAX_GUEST_QUESTIONS: int = 12
    MANUAL_SUMMARY_VERSION: int = 5
    CORS_ALLOW_ORIGINS: str = (
        "http://localhost:8081,"
        "http://127.0.0.1:8081,"
        "http://localhost:19006,"
        "http://127.0.0.1:19006"
    )
    CORS_ALLOW_ORIGIN_REGEX: str = (
        r"^https?://("
        r"(localhost|127\.0\.0\.1|\[::1\])(:\d+)?|"
        r"(192\.168\.\d{1,3}\.\d{1,3})(:\d+)?|"
        r"(10\.\d{1,3}\.\d{1,3}\.\d{1,3})(:\d+)?|"
        r"(172\.(1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})(:\d+)?"
        r")$"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_allow_origins_list(self) -> list[str]:
        """Devuelve los orígenes CORS permitidos normalizados desde configuración."""

        return [
            origin.strip()
            for origin in self.CORS_ALLOW_ORIGINS.split(",")
            if origin.strip()
        ]


settings = Settings()
"""Instancia singleton de configuración para toda la aplicación."""

if settings.GOOGLE_APPLICATION_CREDENTIALS:
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = settings.GOOGLE_APPLICATION_CREDENTIALS
