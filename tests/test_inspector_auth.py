"""Authentication regression checks for the trace inspector."""

import pytest
from fastapi.testclient import TestClient

from rag_system.web import create_app


def test_trace_api_requires_configured_token(tmp_path, monkeypatch):
    monkeypatch.setenv("RAG_INSPECTOR_TOKEN", "test-secret-token")
    with TestClient(create_app(tmp_path)) as client:
        assert client.get("/api/traces").status_code == 401
        assert (
            client.get(
                "/api/traces", headers={"Authorization": "Bearer wrong"}
            ).status_code
            == 401
        )
        response = client.get(
            "/api/traces", headers={"Authorization": "Bearer test-secret-token"}
        )
        assert response.status_code == 200
        assert response.json() == []
        assert client.get("/api/traces/unknown").status_code == 401


def test_local_inspector_without_token(tmp_path, monkeypatch):
    monkeypatch.delenv("RAG_INSPECTOR_TOKEN", raising=False)
    with TestClient(create_app(tmp_path)) as client:
        assert client.get("/api/traces").json() == []


@pytest.mark.parametrize("token", ["", " ", "two words", "café", "line\nbreak"])
def test_invalid_token_configuration_fails_closed(tmp_path, monkeypatch, token):
    monkeypatch.setenv("RAG_INSPECTOR_TOKEN", token)
    with pytest.raises(ValueError, match="RAG_INSPECTOR_TOKEN"):
        create_app(tmp_path)


def test_non_ascii_authorization_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setenv("RAG_INSPECTOR_TOKEN", "test-secret-token")
    with TestClient(create_app(tmp_path)) as client:
        response = client.get(
            "/api/traces", headers=[(b"authorization", b"Bearer \xff")]
        )
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"
