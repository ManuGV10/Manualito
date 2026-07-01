"""Esquemas Pydantic para autenticación y sesión registrada."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

PreferredLanguage = Literal["es", "gl", "en"]
PreferredTheme = Literal["light", "dark", "system"]


class UserRegisterCreate(BaseModel):
    """Payload de registro de usuario."""

    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class UserLoginCreate(BaseModel):
    """Payload de inicio de sesión."""

    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class AuthUserRead(BaseModel):
    """Representación pública del usuario autenticado."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    is_active: bool
    preferred_language: PreferredLanguage
    preferred_theme: PreferredTheme
    avatar_path: str | None = None
    created_at: datetime


class AuthTokenRead(BaseModel):
    """Token bearer junto al usuario autenticado."""

    access_token: str
    token_type: str = "bearer"
    user: AuthUserRead


class GuestSessionRead(BaseModel):
    """Representación pública de una sesión invitada."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    expires_at: datetime
    created_at: datetime
    last_seen_at: datetime
    manuals_created_count: int
    questions_asked_count: int
    is_active: bool


class GuestSessionTokenRead(BaseModel):
    """Token opaco junto a la sesión invitada actual."""

    guest_token: str
    token_type: str = "guest"
    session: GuestSessionRead


class UserPreferencesUpdate(BaseModel):
    """Payload parcial para actualizar preferencias persistidas de cuenta."""

    preferred_language: PreferredLanguage | None = None
    preferred_theme: PreferredTheme | None = None
