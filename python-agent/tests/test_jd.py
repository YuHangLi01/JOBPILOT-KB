"""Tests for /jd router."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_label_tech_jd() -> None:
    res = client.post("/jd/label", json={"jd_text": "Senior Backend Engineer with 5 years Python"})
    assert res.status_code == 200
    body = res.json()
    assert body["job_type"] in ("tech", "product", "design", "ops", "mgmt")
    assert body["level"] in ("junior", "middle", "senior", "lead")
    assert body["locale"] in ("zh", "en")
    assert body["channel"] in ("social", "campus")
    assert 0.0 <= body["confidence"] <= 1.0


def test_label_detects_english_locale() -> None:
    text = "Senior Software Engineer required with advanced Python skills"
    res = client.post("/jd/label", json={"jd_text": text})
    body = res.json()
    assert body["locale"] == "en"


def test_label_detects_chinese_locale() -> None:
    text = "高级后端工程师，需要5年Python开发经验，熟悉分布式系统"
    res = client.post("/jd/label", json={"jd_text": text})
    body = res.json()
    assert body["locale"] == "zh"


def test_label_detects_campus_channel() -> None:
    res = client.post("/jd/label", json={"jd_text": "应届毕业生校招，Python工程师实习岗位"})
    body = res.json()
    assert body["channel"] == "campus"


def test_label_detects_mgmt() -> None:
    text = "研发总监，负责管理50人技术团队，Director of Engineering"
    res = client.post("/jd/label", json={"jd_text": text})
    body = res.json()
    assert body["job_type"] == "mgmt"


def test_label_detects_product() -> None:
    res = client.post("/jd/label", json={"jd_text": "产品经理PM，负责产品规划和用户调研"})
    body = res.json()
    assert body["job_type"] == "product"


def test_label_detects_senior_level() -> None:
    res = client.post("/jd/label", json={"jd_text": "Senior Python Engineer, high level architect"})
    body = res.json()
    assert body["level"] == "senior"


def test_label_detects_junior_level() -> None:
    res = client.post("/jd/label", json={"jd_text": "初级Java工程师，应届毕业生优先"})
    body = res.json()
    assert body["level"] == "junior"


def test_label_empty_jd_returns_422() -> None:
    res = client.post("/jd/label", json={"jd_text": ""})
    assert res.status_code == 422


def test_analyze_jd() -> None:
    res = client.post("/jd/analyze", json={"jd_text": "Python developer with 3 years experience"})
    assert res.status_code == 200
    body = res.json()
    assert body["char_length"] > 0
    assert body["language"] in ("zh", "en")
    assert isinstance(body["has_years_requirement"], bool)
    assert isinstance(body["keywords"], list)


def test_analyze_jd_detects_years() -> None:
    res = client.post("/jd/analyze", json={"jd_text": "需要5年工作经验"})
    body = res.json()
    assert body["has_years_requirement"] is True


def test_analyze_jd_no_years() -> None:
    res = client.post("/jd/analyze", json={"jd_text": "Software engineer position open now"})
    body = res.json()
    assert body["has_years_requirement"] is False
