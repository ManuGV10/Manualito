from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.models.manual import ManualVisibility
from app.services import manual_access_service
from tests.factories import build_actor, build_guest_session, build_manual, build_user


def test_public_manual_is_accessible_even_without_actor(monkeypatch: pytest.MonkeyPatch):
    public_manual = build_manual(visibility=ManualVisibility.PUBLIC, owner_id=3)
    monkeypatch.setattr(manual_access_service.manual_repo, "get_by_id", lambda db, manual_id: public_manual)

    manual = manual_access_service.ensure_manual_access(object(), public_manual.id, actor=None)

    assert manual is public_manual


def test_private_manual_is_rejected_for_non_owner(monkeypatch: pytest.MonkeyPatch):
    private_manual = build_manual(owner_id=8, visibility=ManualVisibility.PRIVATE)
    actor = build_actor(user=build_user(user_id=1))
    monkeypatch.setattr(manual_access_service.manual_repo, "get_by_id", lambda db, manual_id: private_manual)

    with pytest.raises(HTTPException) as captured:
        manual_access_service.ensure_manual_access(object(), private_manual.id, actor)

    assert captured.value.status_code == 404


def test_guest_owner_can_access_temporary_manual(monkeypatch: pytest.MonkeyPatch):
    guest_session = build_guest_session(session_id=21)
    guest_manual = build_manual(
        owner_id=None,
        guest_session_id=guest_session.id,
        visibility=ManualVisibility.TEMPORARY,
    )
    actor = build_actor(guest_session=guest_session)
    monkeypatch.setattr(manual_access_service.manual_repo, "get_by_id", lambda db, manual_id: guest_manual)

    manual = manual_access_service.ensure_manual_access(object(), guest_manual.id, actor)

    assert manual is guest_manual
