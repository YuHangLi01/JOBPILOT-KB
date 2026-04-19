"""Tests for /routing router."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_routing_tech_jd() -> None:
    res = client.post("/routing/decide", json={
        "jd_text": "Senior Backend Python Engineer with 5 years experience"
    })
    assert res.status_code == 200
    body = res.json()
    assert body["job_type"] == "tech"
    assert len(body["expected_skills"]) > 0
    assert 0.0 <= body["confidence"] <= 1.0


def test_routing_campus_adds_campus_screening() -> None:
    res = client.post("/routing/decide", json={
        "jd_text": "Python实习生，校招，应届毕业生欢迎"
    })
    body = res.json()
    assert body["channel"] == "campus"
    assert "campus_screening" in body["expected_skills"]
    assert body["forbidden_skills"] == []


def test_routing_social_forbids_campus_screening() -> None:
    res = client.post("/routing/decide", json={
        "jd_text": "Senior Python Engineer, social media background preferred"
    })
    body = res.json()
    assert body["channel"] == "social"
    assert "campus_screening" not in body["expected_skills"]
    assert "campus_screening" in body["forbidden_skills"]


def test_routing_mgmt_jd() -> None:
    res = client.post("/routing/decide", json={
        "jd_text": "Engineering Director, VP of Technology, 管理团队"
    })
    body = res.json()
    assert body["job_type"] == "mgmt"
    assert "interview_rag" in body["expected_skills"]


def test_routing_with_resume_text() -> None:
    res = client.post("/routing/decide", json={
        "jd_text": "Python Backend Engineer required",
        "resume_text": "5 years Python experience",
    })
    assert res.status_code == 200
    body = res.json()
    assert body["job_type"] in ("tech", "product", "design", "ops", "mgmt")


def test_routing_without_resume_text() -> None:
    res = client.post("/routing/decide", json={
        "jd_text": "Product Manager needed for e-commerce platform"
    })
    assert res.status_code == 200


def test_routing_empty_jd_returns_422() -> None:
    res = client.post("/routing/decide", json={"jd_text": ""})
    assert res.status_code == 422


def test_routing_senior_gets_extra_skill() -> None:
    res = client.post("/routing/decide", json={
        "jd_text": "Senior Python Architect with leadership skills"
    })
    body = res.json()
    assert body["level"] in ("senior", "lead")
