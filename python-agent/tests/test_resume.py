"""Tests for /resume router."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_analyze_resume_basic() -> None:
    res = client.post("/resume/analyze", json={
        "resume_text": "Python developer with 5 years experience. Bachelor degree."
    })
    assert res.status_code == 200
    body = res.json()
    assert "Python" in body["skills"]
    assert body["experience_years"] == 5
    assert body["education_level"] == "bachelor"
    assert body["language"] == "en"


def test_analyze_resume_chinese() -> None:
    res = client.post("/resume/analyze", json={
        "resume_text": "本科毕业，3年Python开发经验，熟悉Django和Docker"
    })
    assert res.status_code == 200
    body = res.json()
    assert body["education_level"] == "bachelor"
    assert body["language"] == "zh"


def test_analyze_resume_phd() -> None:
    res = client.post("/resume/analyze", json={
        "resume_text": "PhD in Computer Science, 2 years research experience"
    })
    body = res.json()
    assert body["education_level"] == "phd"


def test_analyze_resume_master() -> None:
    res = client.post("/resume/analyze", json={
        "resume_text": "Master degree in ML, experience with Deep Learning frameworks"
    })
    body = res.json()
    assert body["education_level"] == "master"


def test_analyze_resume_no_education() -> None:
    res = client.post("/resume/analyze", json={
        "resume_text": "Experienced engineer with React and Vue skills"
    })
    body = res.json()
    assert body["education_level"] == "unknown"


def test_analyze_resume_empty_returns_422() -> None:
    res = client.post("/resume/analyze", json={"resume_text": ""})
    assert res.status_code == 422


def test_analyze_resume_skills_detected() -> None:
    res = client.post("/resume/analyze", json={
        "resume_text": "Python React Docker Kubernetes AWS Redis PostgreSQL Git"
    })
    body = res.json()
    assert len(body["skills"]) >= 5


def test_analyze_resume_summary_nonempty() -> None:
    res = client.post("/resume/analyze", json={
        "resume_text": "Python engineer with 3 years experience"
    })
    body = res.json()
    assert len(body["summary"]) > 0
