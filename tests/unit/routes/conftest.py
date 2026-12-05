from datetime import datetime, timezone
from unittest.mock import AsyncMock

import httpx
import pytest

from hiking_app.app import create_app
from hiking_app.core.dependencies import get_conn
from hiking_app.models import User


def _unexpected_database_access():
    raise RuntimeError(
        "a route test reached get_conn - override the service or repo it depends on"
    )


@pytest.fixture
def app():
    app = create_app()
    app.dependency_overrides[get_conn] = _unexpected_database_access
    return app


@pytest.fixture
def override(app):
    def _override(dependency, replacement):
        app.dependency_overrides[dependency] = lambda: replacement

    return _override


@pytest.fixture
async def client(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def user_service():
    return AsyncMock()


@pytest.fixture
def session_repo():
    return AsyncMock()


@pytest.fixture
def collection_repo():
    return AsyncMock()


@pytest.fixture
def poi_repo():
    return AsyncMock()


@pytest.fixture
def user():
    return User(
        id=7,
        username="hiker",
        email="mail@example.com",
        create_ts=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
