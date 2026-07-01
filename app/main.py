"""Punto de entrada principal de la API.

Configura la aplicación FastAPI y registra los routers disponibles.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.routers import (
    auth,
    guest_sessions,
    health,
    history,
    manual_pages,
    manuals,
    manual_chunking,
    manual_embedding,
    manual_llm,
    manual_tts,
    repository,
)

# Instancia global de la aplicación FastAPI
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins_list,
    allow_origin_regex=settings.CORS_ALLOW_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(guest_sessions.router)
app.include_router(history.router)
app.include_router(manuals.router)
app.include_router(repository.router)
app.include_router(manual_pages.router)
app.include_router(manual_chunking.router)
app.include_router(manual_embedding.router)
app.include_router(manual_llm.router)
app.include_router(manual_tts.router)

app.mount("/storage", StaticFiles(directory=Path(settings.STORAGE_DIR)), name="storage")
