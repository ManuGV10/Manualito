from __future__ import annotations

from app.db.session import get_db
from app.models.manual import ManualVisibility
from app.routers import manual_llm
from app.schemas.manual_llm import ManualAnswerRead, ManualQuestionCreate
from app.services.auth_dependencies import get_optional_session_actor
from tests.factories import build_actor, build_manual, build_user, utc_now


def test_health_endpoint_returns_healthy(client):
    response = client.get("/health/")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_repository_endpoint_returns_public_manuals_from_service(client, monkeypatch):
    expected_manual = build_manual(
        manual_id=7,
        title="Terraforming Mars",
        visibility=ManualVisibility.PUBLIC,
        owner_id=3,
        created_at=utc_now(),
        updated_at=utc_now(),
    )

    def fake_list_public_manuals(db, *, skip, limit, title_query):
        assert skip == 2
        assert limit == 5
        assert title_query == "mars"
        return [expected_manual]

    monkeypatch.setattr(
        "app.routers.repository.manual_services.list_public_manuals",
        fake_list_public_manuals,
    )
    client.app.dependency_overrides[get_db] = lambda: object()

    response = client.get("/repository/manuals/", params={"skip": 2, "limit": 5, "q": "mars"})

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == 7
    assert data[0]["visibility"] == "PUBLIC"
    assert data[0]["title"] == "Terraforming Mars"


def test_manual_llm_question_endpoint_delegates_to_service(client, monkeypatch):
    expected_answer = ManualAnswerRead(
        manual_id=12,
        question="¿Cuánto dura la partida?",
        answer="El manual no fija una duración exacta de partida.",
        insufficient_context=True,
        confidence=0.62,
        sources=[
            {
                "vector_id": "manual:12:page:6:chunk:1",
                "page_number": 6,
                "chunk_index": 1,
                "distance": 0.11,
            }
        ],
        history_entry_id=33,
    )
    fake_actor = build_actor(user=build_user(user_id=9))
    call_log: dict[str, object] = {}

    def fake_ask_manual_question(db, *, manual_id, payload, actor):
        call_log["db"] = db
        call_log["manual_id"] = manual_id
        call_log["payload"] = payload
        call_log["actor"] = actor
        return expected_answer

    monkeypatch.setattr(manual_llm.service, "ask_manual_question", fake_ask_manual_question)
    client.app.dependency_overrides[get_db] = lambda: object()
    client.app.dependency_overrides[get_optional_session_actor] = lambda: fake_actor

    response = client.post(
        "/manuals/12/llm/question",
        json={"question": "¿Cuánto dura la partida?"},
    )

    assert response.status_code == 200
    assert response.json()["history_entry_id"] == 33
    assert response.json()["sources"][0]["page_number"] == 6
    assert call_log["manual_id"] == 12
    assert isinstance(call_log["payload"], ManualQuestionCreate)
    assert call_log["payload"].question == "¿Cuánto dura la partida?"
    assert call_log["actor"] == fake_actor
