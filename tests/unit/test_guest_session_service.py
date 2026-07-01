from __future__ import annotations

from fastapi import HTTPException

from app.services.guest_session_service import (
    require_guest_capacity_for_manual,
    require_guest_capacity_for_question,
)
from tests.factories import build_guest_session


def test_require_guest_capacity_for_manual_allows_values_below_limit():
    require_guest_capacity_for_manual(1)


def test_require_guest_capacity_for_manual_rejects_at_limit():
    try:
        require_guest_capacity_for_manual(2)
    except HTTPException as exc:
        assert exc.status_code == 409
        assert "límite de manuales temporales" in exc.detail
    else:
        raise AssertionError("Se esperaba HTTPException cuando el invitado supera el límite de manuales.")


def test_require_guest_capacity_for_question_allows_values_below_limit():
    session = build_guest_session(questions_asked_count=11)
    require_guest_capacity_for_question(session)


def test_require_guest_capacity_for_question_rejects_at_limit():
    session = build_guest_session(questions_asked_count=12)

    try:
        require_guest_capacity_for_question(session)
    except HTTPException as exc:
        assert exc.status_code == 429
        assert "límite de preguntas" in exc.detail
    else:
        raise AssertionError("Se esperaba HTTPException cuando el invitado supera el límite de preguntas.")
