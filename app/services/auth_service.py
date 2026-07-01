"""Lógica de autenticación, hashing y tokens bearer."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.user import User
from app.schemas.auth import UserLoginCreate, UserRegisterCreate
from app.services import auth_repo


class InvalidTokenError(Exception):
    """Señala un token inválido o expirado."""


def register_user(db: Session, payload: UserRegisterCreate) -> tuple[User, str]:
    """Registra un usuario y devuelve su token bearer."""

    email = _normalize_email(payload.email)
    password = payload.password.strip()

    if auth_repo.get_by_email(db, email) is not None:
        raise HTTPException(status_code=409, detail="Ya existe un usuario registrado con ese email.")

    user = auth_repo.create(
        db,
        email=email,
        password_hash=hash_password(password),
    )
    db.commit()
    db.refresh(user)
    return user, create_access_token(user.id)


def login_user(db: Session, payload: UserLoginCreate) -> tuple[User, str]:
    """Autentica un usuario existente y devuelve su token bearer."""

    email = _normalize_email(payload.email)
    password = payload.password.strip()
    user = auth_repo.get_by_email(db, email)

    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Credenciales inválidas.")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="La cuenta está desactivada.")

    return user, create_access_token(user.id)


def get_user_from_token(db: Session, token: str) -> User:
    """Recupera un usuario a partir de un bearer token válido."""

    payload = decode_access_token(token)
    raw_user_id = payload.get("sub")
    if raw_user_id is None:
        raise InvalidTokenError("Token sin sujeto.")

    try:
        user_id = int(raw_user_id)
    except (TypeError, ValueError) as exc:
        raise InvalidTokenError("Sujeto de token inválido.") from exc

    user = auth_repo.get_by_id(db, user_id)
    if user is None:
        raise InvalidTokenError("Usuario no encontrado para el token.")

    if not user.is_active:
        raise InvalidTokenError("Usuario inactivo.")

    return user


def hash_password(password: str) -> str:
    """Hashea una contraseña de usuario."""

    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Comprueba una contraseña contra su hash."""

    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user_id: int) -> str:
    """Genera un bearer token firmado tipo JWT sin dependencias externas."""

    header = {"alg": settings.AUTH_ALGORITHM, "typ": "JWT"}
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.AUTH_ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "exp": int(expires_at.timestamp()),
    }

    encoded_header = _encode_json(header)
    encoded_payload = _encode_json(payload)
    signing_input = f"{encoded_header}.{encoded_payload}".encode("utf-8")
    signature = _sign(signing_input)
    encoded_signature = _b64url_encode(signature)

    return f"{encoded_header}.{encoded_payload}.{encoded_signature}"


def decode_access_token(token: str) -> dict:
    """Valida y decodifica un bearer token firmado."""

    parts = token.split(".")
    if len(parts) != 3:
        raise InvalidTokenError("Formato de token inválido.")

    encoded_header, encoded_payload, encoded_signature = parts
    signing_input = f"{encoded_header}.{encoded_payload}".encode("utf-8")
    expected_signature = _sign(signing_input)
    received_signature = _b64url_decode(encoded_signature)

    if not hmac.compare_digest(expected_signature, received_signature):
        raise InvalidTokenError("Firma de token inválida.")

    header = json.loads(_b64url_decode(encoded_header))
    if header.get("alg") != settings.AUTH_ALGORITHM:
        raise InvalidTokenError("Algoritmo no soportado.")

    payload = json.loads(_b64url_decode(encoded_payload))
    expires_at = payload.get("exp")
    if expires_at is None:
        raise InvalidTokenError("Token sin expiración.")

    if int(expires_at) < int(datetime.now(timezone.utc).timestamp()):
        raise InvalidTokenError("Token expirado.")

    return payload


def _normalize_email(email: str) -> str:
    """Normaliza y valida mínimamente un email."""

    normalized = email.strip().lower()
    if not normalized or "@" not in normalized:
        raise HTTPException(status_code=400, detail="Debe proporcionar un email válido.")
    return normalized


def _encode_json(value: dict) -> str:
    """Serializa y codifica en base64url estable."""

    return _b64url_encode(
        json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8")
    )


def _sign(data: bytes) -> bytes:
    """Firma el token con HMAC-SHA256."""

    if settings.AUTH_ALGORITHM != "HS256":
        raise RuntimeError("Solo se soporta HS256 en la configuración actual.")

    return hmac.new(
        settings.AUTH_SECRET_KEY.encode("utf-8"),
        data,
        hashlib.sha256,
    ).digest()


def _b64url_encode(raw: bytes) -> str:
    """Codifica en base64url sin padding."""

    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("utf-8")


def _b64url_decode(raw: str) -> bytes:
    """Decodifica base64url tolerando ausencia de padding."""

    padding = "=" * (-len(raw) % 4)
    return base64.urlsafe_b64decode(raw + padding)
