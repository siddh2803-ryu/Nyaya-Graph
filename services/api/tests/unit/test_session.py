"""
Unit tests for Session, Actors, and Health endpoints
Validating SHL-01, SHL-02, SHL-03, Section 8.5 and Section 8.6.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_list_actors(client):
    """SHL-01: List seeded demo identities for role switcher."""
    response = client.get("/api/actors")
    assert response.status_code == 200
    actors = response.json()
    assert len(actors) >= 4

    roles = {a["role"] for a in actors}
    assert "ISSUER" in roles
    assert "LAWYER" in roles
    assert "ADMIN" in roles


def test_session_lifecycle(client):
    """SHL-01 & SHL-02: Setting, reading, and clearing session cookie."""
    # 1. Switch to Court Issuer
    resp = client.post("/api/session", json={"actor_id": "actor-issuer-dlhc-04"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["role"] == "ISSUER"
    assert data["bench_id"] == "DLHC-DB-04"
    assert "nyayagraph_session" in resp.cookies

    # 2. Verify current session via cookie
    cookie_val = resp.cookies["nyayagraph_session"]
    resp2 = client.get("/api/session", cookies={"nyayagraph_session": cookie_val})
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert data2["actor_id"] == "actor-issuer-dlhc-04"
    assert data2["role"] == "ISSUER"

    # 3. Clear session
    resp3 = client.delete("/api/session")
    assert resp3.status_code == 200


def test_error_format_conformance(client):
    """Section 8.5 & 9.8: Uniform error structure {code, message, details}."""
    resp = client.post("/api/session", json={"actor_id": "non-existent-actor-id"})
    assert resp.status_code == 404
    body = resp.json()
    assert "code" in body
    assert "message" in body
    assert "details" in body
    assert body["code"] == "ACTOR_NOT_FOUND"


def test_health_check_endpoint(client):
    """Section 8.5: GET /api/health reports DB and key status."""
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"
    assert body["bench_keys"] == "loaded"
