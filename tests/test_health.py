from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_ready_endpoint_reports_safe_status() -> None:
    response = client.get("/health/ready")

    assert response.status_code in {200, 503}
    body = response.json()
    assert set(body) == {"status", "database", "chroma"}
