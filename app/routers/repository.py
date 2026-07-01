"""Endpoints HTTP para el repositorio público de manuales."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.manual import ManualRead
from app.services import manual_services

router = APIRouter(prefix="/repository/manuals", tags=["repository"])
db_dependency = Annotated[Session, Depends(get_db)]


@router.get("/", response_model=list[ManualRead])
def list_public_manuals(
    db: db_dependency,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    q: str | None = Query(None, min_length=1, description="Filtro opcional por título"),
):
    """Lista manuales visibles en el repositorio público."""

    return manual_services.list_public_manuals(db, skip=skip, limit=limit, title_query=q)
