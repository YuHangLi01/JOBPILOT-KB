"""Resume analysis router — stub responses."""
from __future__ import annotations

import re

from fastapi import APIRouter

from app.schemas.resume import ResumeAnalyzeRequest, ResumeAnalyzeResponse

router = APIRouter(prefix="/resume", tags=["Resume"])

_EN_RE = re.compile(r"[a-zA-Z]{3,}")
_CJK_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]")
_SKILL_PATTERNS = [
    "Python", "Java", "TypeScript", "JavaScript", "Go", "Rust",
    "React", "Vue", "Angular", "Node",
    "FastAPI", "Django", "Spring",
    "Docker", "Kubernetes", "AWS", "GCP", "Azure",
    "MySQL", "PostgreSQL", "Redis", "MongoDB",
    "Machine Learning", "Deep Learning", "NLP",
    "SQL", "Git", "Linux",
]


@router.post("/analyze", response_model=ResumeAnalyzeResponse, summary="Analyze a resume")
async def analyze_resume(req: ResumeAnalyzeRequest) -> ResumeAnalyzeResponse:
    """
    Extract skills, experience, education, and language from a resume.

    **Stub**: uses keyword matching. Replace with LLM extraction in production.
    """
    text = req.resume_text
    cjk_chars = len(_CJK_RE.findall(text))
    en_chars = sum(len(m.group()) for m in _EN_RE.finditer(text))
    # If any meaningful CJK content, treat as Chinese
    language = "zh" if cjk_chars >= 3 else ("en" if en_chars > len(text) * 0.3 else "zh")

    found_skills = [s for s in _SKILL_PATTERNS if re.search(s, text, re.IGNORECASE)]

    years_matches = re.findall(r"(\d+)\s*(?:年|years?)", text, re.IGNORECASE)
    experience_years = max((int(y) for y in years_matches), default=0)

    phd_kw = re.search(r"博士|PhD|Ph\.D", text, re.IGNORECASE)
    master_kw = re.search(r"硕士|Master|研究生", text, re.IGNORECASE)
    bachelor_kw = re.search(r"本科|Bachelor|学士|大学", text, re.IGNORECASE)
    if phd_kw:
        education = "phd"
    elif master_kw:
        education = "master"
    elif bachelor_kw:
        education = "bachelor"
    else:
        education = "unknown"

    return ResumeAnalyzeResponse(
        skills=found_skills,
        experience_years=experience_years,
        education_level=education,  # type: ignore[arg-type]
        language=language,  # type: ignore[arg-type]
        summary=f"Detected {len(found_skills)} skills, {experience_years} years experience",
    )
