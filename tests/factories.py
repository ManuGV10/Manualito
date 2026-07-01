from __future__ import annotations

from datetime import datetime, timezone

from app.models.guest_session import GuestSession
from app.models.manual import Manual, ManualRagStatus, ManualStatus, ManualVisibility
from app.models.manual_summary import ManualSummary
from app.models.user import User
from app.services.guest_session_service import SessionActor


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def build_user(*, user_id: int = 1, email: str = "test@example.com") -> User:
    return User(
        id=user_id,
        email=email,
        password_hash="hashed-password",
        is_active=True,
    )


def build_guest_session(
    *,
    session_id: int = 1,
    questions_asked_count: int = 0,
    manuals_created_count: int = 0,
) -> GuestSession:
    return GuestSession(
        id=session_id,
        session_token_hash="hash",
        expires_at=utc_now(),
        is_active=True,
        questions_asked_count=questions_asked_count,
        manuals_created_count=manuals_created_count,
    )


def build_manual(
    *,
    manual_id: int = 1,
    title: str = "Manual de prueba",
    owner_id: int | None = 1,
    guest_session_id: int | None = None,
    visibility: ManualVisibility = ManualVisibility.PRIVATE,
    status: ManualStatus = ManualStatus.READY,
    rag_status: ManualRagStatus = ManualRagStatus.READY,
    created_at: datetime | None = None,
    updated_at: datetime | None = None,
) -> Manual:
    timestamp = created_at or utc_now()
    return Manual(
        id=manual_id,
        owner_id=owner_id,
        guest_session_id=guest_session_id,
        title=title,
        language="es",
        visibility=visibility,
        status=status,
        rag_status=rag_status,
        created_at=timestamp,
        updated_at=updated_at or timestamp,
    )


def build_summary(
    *,
    manual_id: int = 1,
    rag_index_version: int = 1,
    rag_last_indexed_at: datetime | None = None,
    summary_version: int = 5,
) -> ManualSummary:
    return ManualSummary(
        manual_id=manual_id,
        summary="Resumen",
        objective="Objetivo",
        setup="Preparación",
        turn_flow="Turno",
        scoring_or_win_condition="Victoria",
        important_rules=["Regla 1"],
        ambiguities_or_missing_info=["Ambigüedad 1"],
        rag_index_version=rag_index_version,
        rag_last_indexed_at=rag_last_indexed_at or utc_now(),
        summary_version=summary_version,
    )


def build_actor(
    *,
    user: User | None = None,
    guest_session: GuestSession | None = None,
) -> SessionActor:
    return SessionActor(user=user, guest_session=guest_session)
