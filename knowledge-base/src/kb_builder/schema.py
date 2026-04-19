"""
Shared Pydantic schemas for the JD dataset pipeline.
RawJD  — raw crawled record (before cleaning)
CleanJD — cleaned, validated record ready for annotation

Interview schemas (P2.1-R):
RawInterview      — normalized raw interview text from open-source corpora
InterviewTurn     — single turn in a structured interview dialogue
StructuredInterview — LLM-structurized interview with quality score
"""

import hashlib
from datetime import UTC, datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


def make_jd_id(source: str, company: str, title: str, url: str) -> str:
    """Deterministic 12-char ID derived from source metadata."""
    raw = f"{source}|{company}|{title}|{url}"
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


_SOURCE_LITERAL = Literal[
    "boss", "lagou", "linkedin", "kaggle",
    "zhilian_2025", "zhilian_2024", "itjobs",
]


class RawJD(BaseModel):
    jd_id: str = Field(description="sha256(source+company+title+url)[:12]")
    source: _SOURCE_LITERAL
    source_url: Optional[str] = None
    crawled_at: datetime

    company: str
    job_title: str
    location: Optional[str] = None
    publish_date: Optional[str] = None

    description: str
    requirements: Optional[str] = None

    # raw_html is stored locally only, never committed to Git
    raw_html: Optional[str] = Field(default=None, exclude=True)

    @classmethod
    def create(
        cls,
        source: _SOURCE_LITERAL,
        company: str,
        job_title: str,
        description: str,
        source_url: Optional[str] = None,
        crawled_at: Optional[datetime] = None,
        **kwargs,
    ) -> "RawJD":
        jd_id = make_jd_id(source, company, job_title, source_url or "")
        return cls(
            jd_id=jd_id,
            source=source,
            source_url=source_url,
            crawled_at=crawled_at or datetime.now(UTC),
            company=company,
            job_title=job_title,
            description=description,
            **kwargs,
        )


class CleanJD(BaseModel):
    jd_id: str
    source: str
    source_url: Optional[str] = None
    crawled_at: datetime

    company: str
    job_title: str
    location: Optional[str] = None

    jd_text: str = Field(min_length=200, max_length=2000)
    char_length: int
    language: Literal["zh", "en", "mixed"]
    category: Optional[Literal["tech", "product", "design", "ops", "mgmt"]] = None

    @model_validator(mode="after")
    def sync_char_length(self) -> "CleanJD":
        self.char_length = len(self.jd_text)
        return self


# ---------------------------------------------------------------------------
# Interview dataset schemas (P2.1-R)
# ---------------------------------------------------------------------------

InterviewStage = Literal[
    "intro",              # 自我介绍
    "project_deep_dive",  # 项目深挖
    "tech_qa",            # 技术问答
    "scenario",           # 场景题 / 算法题
    "reverse",            # 候选人反问
    "closing",            # 面试结束
]

InterviewOutcome = Literal["offer", "rejected", "pending", "withdrew", "unknown"]
TurnRole = Literal["interviewer", "candidate"]


def make_interview_id(source: str, source_url: Optional[str], title: Optional[str]) -> str:
    """Deterministic 12-char ID for a raw interview record."""
    raw = f"{source}|{source_url or ''}|{title or ''}"
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


class RawInterview(BaseModel):
    """从开源语料归一化后未结构化的原始面经。"""

    interview_id: str  # sha256(source + source_url + title)[:12]
    source: Literal[
        "github_md",   # GitHub 聚合仓库的 Markdown 段落
        "kaggle_qa",   # Kaggle interview QA 数据集
        "hf_qa",       # HuggingFace interview/glassdoor 数据集
        "synthetic",   # LLM 合成（兜底）
    ]
    source_url: Optional[str] = None
    source_repo: Optional[str] = None      # e.g. "315386775/DeepLearing-Interview-Awesome-2024"
    source_commit: Optional[str] = None    # GitHub commit hash

    # crawled_at semantics: ingest_at (field name kept for downstream compatibility)
    crawled_at: datetime

    title: Optional[str] = None            # Markdown section title or dataset row title
    company_hint: Optional[str] = None     # rough extraction from title / path / tags
    position_hint: Optional[str] = None

    raw_text: str = Field(min_length=100)  # cleaned paragraph text

    post_year: Optional[int] = None
    post_month: Optional[int] = None


class InterviewTurn(BaseModel):
    turn_id: int  # starts at 1
    role: TurnRole
    content: str = Field(min_length=1)
    stage: InterviewStage


class StructuredInterview(BaseModel):
    """LLM-structurized interview record — schema must not change (RAG contract)."""

    interview_id: str
    source: str
    source_url: Optional[str] = None
    crawled_at: datetime

    company: str
    position: str
    level: Optional[str] = None
    year: Optional[int] = None

    turns: list[InterviewTurn] = Field(min_length=4)
    stage_labels: list[InterviewStage]

    outcome: InterviewOutcome = "unknown"

    structurization_model: str
    quality_score: float = Field(ge=0.0, le=1.0)
    quality_reasons: list[str] = []

    @field_validator("stage_labels")
    @classmethod
    def ensure_stage_coverage(cls, v: list[InterviewStage]) -> list[InterviewStage]:
        required = {"intro", "project_deep_dive", "tech_qa"}
        if not required.issubset(set(v)):
            raise ValueError(f"stage_labels must cover {required}, got {set(v)}")
        return v
