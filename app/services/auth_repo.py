"""Repositorio de acceso a datos para usuarios registrados."""

from sqlalchemy.orm import Session

from app.models.user import User


def create(db: Session, *, email: str, password_hash: str) -> User:
    """Crea un usuario registrado."""

    user = User(email=email, password_hash=password_hash)
    db.add(user)
    return user


def get_by_email(db: Session, email: str) -> User | None:
    """Obtiene un usuario por email normalizado."""

    return db.query(User).filter(User.email == email).first()


def get_by_id(db: Session, user_id: int) -> User | None:
    """Obtiene un usuario por ID."""

    return db.query(User).filter(User.id == user_id).first()


def update_preferences(
    db: Session,
    user: User,
    *,
    preferred_language: str | None = None,
    preferred_theme: str | None = None,
) -> User:
    """Actualiza preferencias persistidas del usuario."""

    if preferred_language is not None:
        user.preferred_language = preferred_language
    if preferred_theme is not None:
        user.preferred_theme = preferred_theme
    db.add(user)
    return user


def update_avatar_path(db: Session, user: User, *, avatar_path: str | None) -> User:
    """Actualiza la ruta pública del avatar del usuario."""

    user.avatar_path = avatar_path
    db.add(user)
    return user
