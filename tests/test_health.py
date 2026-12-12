from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_reports_environment_from_settings():
    app.dependency_overrides[get_settings] = lambda: Settings(
        app_name="test", environment="test-env", log_level="info"
    )
    try:
        response = client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.json() == {"status": "ok", "environment": "test-env"}


def test_settings_read_from_environment(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "staging")
    monkeypatch.setenv("LOG_LEVEL", "debug")

    settings = get_settings()

    assert settings.environment == "staging"
    assert settings.log_level == "debug"
