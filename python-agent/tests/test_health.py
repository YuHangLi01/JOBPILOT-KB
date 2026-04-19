"""Tests for /health and root endpoints."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_ok() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert "version" in body


def test_root_redirects_to_docs_hint() -> None:
    res = client.get("/")
    assert res.status_code == 200
    assert "Python Agent" in res.json()["message"]
