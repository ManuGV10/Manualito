"""Servicios de perfil y preferencias persistidas de usuario."""

from pathlib import Path

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.user import User
from app.schemas.auth import UserPreferencesUpdate
from app.services import auth_repo
from app.services.storage_service import StorageService

ALLOWED_AVATAR_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".heic"}


def update_user_preferences(db: Session, user: User, payload: UserPreferencesUpdate) -> User:
    """Actualiza las preferencias persistidas de un usuario autenticado."""

    auth_repo.update_preferences(
        db,
        user,
        preferred_language=payload.preferred_language,
        preferred_theme=payload.preferred_theme,
    )
    db.commit()
    db.refresh(user)
    return user


def update_user_avatar(db: Session, user: User, avatar: UploadFile) -> User:
    """Valida y reemplaza el avatar persistido del usuario."""

    _validate_avatar_upload(avatar)

    storage = StorageService(settings.STORAGE_DIR)

    try:
        storage.save_user_avatar(user.id, avatar)
        auth_repo.update_avatar_path(
            db,
            user,
            avatar_path=storage.get_user_avatar_public_path(user.id),
        )
        db.commit()
        db.refresh(user)
        return user
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"No se pudo guardar el avatar: {str(exc)}")


def delete_user_avatar(db: Session, user: User) -> User:
    """Elimina el avatar del usuario y restaura el estado sin imagen."""

    storage = StorageService(settings.STORAGE_DIR)

    try:
        storage.delete_user_avatar(user.id)
        auth_repo.update_avatar_path(db, user, avatar_path=None)
        db.commit()
        db.refresh(user)
        return user
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"No se pudo eliminar el avatar: {str(exc)}")


def _validate_avatar_upload(avatar: UploadFile | None) -> None:
    if avatar is None:
        raise HTTPException(status_code=400, detail="Debe subir una imagen de avatar.")

    extension = Path(avatar.filename or "").suffix.lower()
    content_type = (avatar.content_type or "").lower()
    has_valid_extension = extension in ALLOWED_AVATAR_EXTENSIONS
    has_valid_mime = content_type.startswith("image/")

    if not has_valid_extension and not has_valid_mime:
        raise HTTPException(
            status_code=400,
            detail="El avatar debe ser una imagen compatible (JPG, PNG, WEBP o HEIC).",
        )

    max_size = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024
    file_size = getattr(avatar, "size", None)
    if file_size and file_size > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"El avatar no puede exceder {settings.MAX_IMAGE_SIZE_MB}MB.",
        )
