from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.main import app, with_cors


def test_allowed_frontend_origins_receive_cors_headers() -> None:
    client = TestClient(app)

    for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        response = client.get("/health", headers={"Origin": origin})

        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin
        assert response.headers["access-control-allow-credentials"] == "true"
        assert "Origin" in response.headers["vary"]


def test_cors_preflight_allows_authenticated_json_post() -> None:
    client = TestClient(app)
    origin = "http://localhost:5173"
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert response.headers["access-control-allow-credentials"] == "true"
    assert "POST" in response.headers["access-control-allow-methods"]
    allowed_headers = response.headers["access-control-allow-headers"].lower()
    assert "authorization" in allowed_headers
    assert "content-type" in allowed_headers


def test_unlisted_origin_is_not_granted_cors_access() -> None:
    client = TestClient(app)
    response = client.get("/health", headers={"Origin": "http://localhost:3000"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_unhandled_server_error_still_receives_cors_headers() -> None:
    application = FastAPI()

    @application.get("/failure")
    async def failure() -> None:
        raise RuntimeError("synthetic test failure")

    client = TestClient(with_cors(application), raise_server_exceptions=False)
    response = client.get(
        "/failure",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.headers["access-control-allow-credentials"] == "true"
