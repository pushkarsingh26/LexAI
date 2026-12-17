import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(Settings(database_path=tmp_path / "test.sqlite3"))
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_sqlite_foreign_keys(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}

    with client.app.state.database.sessions() as session:
        assert session.execute(text("PRAGMA foreign_keys")).scalar_one() == 1


@pytest.mark.parametrize("origin, allowed", [
    ("http://localhost:5173", True),
    ("https://example.com", False),
])
def test_health_cors(client, origin, allowed):
    response = client.get("/health", headers={"Origin": origin})
    assert response.headers.get("access-control-allow-origin") == (origin if allowed else None)


def test_missing_route_envelope(client):
    response = client.get("/missing")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Not Found"}}


def test_health_when_database_is_unavailable(client, monkeypatch):
    def fail():
        raise OperationalError(None, None, RuntimeError("test database failure"))

    monkeypatch.setattr(client.app.state.database, "check_connection", fail)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {
        "error": {"code": "service_unavailable", "message": "Database unavailable"}
    }
