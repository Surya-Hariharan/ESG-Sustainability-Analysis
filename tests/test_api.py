from fastapi.testclient import TestClient

from backend.main import app
from backend.security import limiter
from backend.services.database import db_service
from backend.services.groq_service import groq_service


def test_company_search_route_and_nullable_scores(monkeypatch):
    calls = []

    def search(query, sector, limit):
        calls.append((query, sector, limit))
        return [{"symbol": "TEST", "name": "Test Utility", "sector": None, "total_esg_risk_score": None}]

    monkeypatch.setattr(db_service, "search_companies", search)
    response = TestClient(app).get("/api/analytics/companies/search", params={"q": " TEST "})
    assert response.status_code == 200
    assert calls == [("TEST", None, 20)]
    assert response.json()[0]["total_esg_risk_score"] is None


def test_limits_and_headers(monkeypatch):
    limiter.reset()
    monkeypatch.setattr(groq_service, "is_available", lambda: False)
    client = TestClient(app)
    assert client.post("/api/agents/chat", json={
        "message": "Hello",
        "history": [{"role": "system", "content": "Test"}],
    }).status_code == 422

    oversized = client.post("/api/agents/chat", content=b"x" * (256 * 1024 + 1))
    assert oversized.status_code == 413
    assert oversized.headers["x-content-type-options"] == "nosniff"

    streamed = client.post(
        "/api/agents/chat",
        content=iter((b"x" * (128 * 1024), b"x" * (128 * 1024 + 1))),
    )
    assert streamed.status_code == 413

    limiter.reset()
    for _ in range(10):
        reply = client.post("/api/agents/chat", json={"message": "Hello"})
        assert reply.status_code == 200
        assert reply.json()["success"] is False
    assert client.post("/api/agents/chat", json={"message": "Hello"}).status_code == 429
    limiter.reset()


def test_cors_uses_the_configured_frontend():
    client = TestClient(app)
    for origin, expected in (("http://127.0.0.1:8080", 200), ("https://outside.example", 400)):
        response = client.options("/api/agents/chat", headers={
            "Origin": origin, "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        })
        assert response.status_code == expected
        if expected == 200:
            assert response.headers["access-control-allow-origin"] == origin
