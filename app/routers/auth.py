"""Endpoints HTTP para autenticación básica de usuarios registrados."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthTokenRead,
    AuthUserRead,
    UserLoginCreate,
    UserPreferencesUpdate,
    UserRegisterCreate,
)
from app.services.auth_dependencies import get_current_user
from app.services.auth_service import login_user, register_user
from app.services.user_profile_service import delete_user_avatar, update_user_avatar, update_user_preferences

router = APIRouter(prefix="/auth", tags=["auth"])
db_dependency = Annotated[Session, Depends(get_db)]
current_user_dependency = Annotated[User, Depends(get_current_user)]


@router.post("/register", response_model=AuthTokenRead, status_code=201)
def register(payload: UserRegisterCreate, db: db_dependency):
    """Registra un usuario y devuelve su sesión bearer."""

    user, token = register_user(db, payload)
    return AuthTokenRead(access_token=token, user=user)


@router.post("/login", response_model=AuthTokenRead)
def login(payload: UserLoginCreate, db: db_dependency):
    """Autentica un usuario y devuelve su sesión bearer."""

    user, token = login_user(db, payload)
    return AuthTokenRead(access_token=token, user=user)


@router.get("/me", response_model=AuthUserRead)
def me(current_user: current_user_dependency):
    """Devuelve el usuario autenticado actual."""

    return current_user


@router.patch("/me/preferences", response_model=AuthUserRead)
def update_preferences(
    payload: UserPreferencesUpdate,
    db: db_dependency,
    current_user: current_user_dependency,
):
    """Actualiza las preferencias persistidas del usuario autenticado."""

    return update_user_preferences(db, current_user, payload)


@router.post("/me/avatar", response_model=AuthUserRead)
def upload_avatar(
    db: db_dependency,
    current_user: current_user_dependency,
    avatar: UploadFile = File(...),
):
    """Sube o reemplaza el avatar del usuario autenticado."""

    return update_user_avatar(db, current_user, avatar)


@router.delete("/me/avatar", response_model=AuthUserRead)
def remove_avatar(
    db: db_dependency,
    current_user: current_user_dependency,
):
    """Elimina el avatar persistido del usuario autenticado."""

    return delete_user_avatar(db, current_user)
