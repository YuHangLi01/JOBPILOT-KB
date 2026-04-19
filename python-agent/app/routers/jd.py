"""JD labelling and analysis router — stub responses."""
from __future__ import annotations

import re

from fastapi import APIRouter

from app.schemas.jd import (
    JdAnalyzeRequest,
    JdAnalyzeResponse,
    JdLabelRequest,
    JdLabelResponse,
)

router = APIRouter(prefix="/jd", tags=["JD"])

_EN_RE = re.compile(r"[a-zA-Z]{3,}")


@router.post("/label", response_model=JdLabelResponse, summary="Classify a JD")
async def label_jd(req: JdLabelRequest) -> JdLabelResponse:
    """
    Classify a job description into job_type / level / locale / channel.

    **Stub**: returns plausible values derived from simple heuristics.
    Replace with LLM call in production.
    """
    text = req.jd_text
    en_ratio = sum(len(m.group()) for m in _EN_RE.finditer(text)) / max(len(text), 1)
    locale = "en" if en_ratio > 0.5 else "zh"

    campus_kw = re.search(r"实习|校招|应届|intern|campus", text, re.IGNORECASE)
    channel = "campus" if campus_kw else "social"

    mgmt_kw = re.search(r"总监|VP|director|manager|管理", text, re.IGNORECASE)
    product_kw = re.search(r"产品|product manager|PM\b", text, re.IGNORECASE)
    if mgmt_kw:
        job_type, sub_type = "mgmt", "team_lead"
    elif product_kw:
        job_type, sub_type = "product", "pm"
    else:
        job_type, sub_type = "tech", "backend"

    senior_kw = re.search(r"高级|senior|lead|架构师", text, re.IGNORECASE)
    junior_kw = re.search(r"初级|junior|应届|实习", text, re.IGNORECASE)
    if senior_kw:
        level = "senior"
    elif junior_kw:
        level = "junior"
    else:
        level = "middle"

    return JdLabelResponse(
        job_type=job_type,  # type: ignore[arg-type]
        sub_type=sub_type,
        level=level,  # type: ignore[arg-type]
        locale=locale,  # type: ignore[arg-type]
        channel=channel,  # type: ignore[arg-type]
        reasoning="Stub heuristic classification",
        confidence=0.5,
    )


@router.post("/analyze", response_model=JdAnalyzeResponse, summary="Analyze JD metadata")
async def analyze_jd(req: JdAnalyzeRequest) -> JdAnalyzeResponse:
    """Return basic JD metadata (length, language, keywords). Stub implementation."""
    text = req.jd_text
    en_ratio = sum(len(m.group()) for m in _EN_RE.finditer(text)) / max(len(text), 1)
    years_match = re.search(r"(\d+)\s*年", text) or re.search(r"(\d+)\s*year", text, re.IGNORECASE)

    keywords: list[str] = list({
        w for w in re.findall(r"[A-Za-z\u4e00-\u9fff]{2,}", text)
        if len(w) >= 3
    })[:10]

    return JdAnalyzeResponse(
        char_length=len(text),
        language="en" if en_ratio > 0.5 else "zh",
        has_years_requirement=bool(years_match),
        estimated_salary_range=None,
        keywords=keywords,
    )
