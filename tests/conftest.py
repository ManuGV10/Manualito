from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.factories import utc_now


@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def now_utc():
    return utc_now()
