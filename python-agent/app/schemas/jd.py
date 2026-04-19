"""Pydantic schemas for JD labelling endpoints."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

JobType = Literal["tech", "product", "design", "ops", "mgmt"]
Level = Literal["junior", "middle", "senior", "lead"]
Locale = Literal["zh", "en"]
Channel = Literal["social", "campus"]


class JdLabelRequest(BaseModel):
    jd_text: str = Field(..., min_length=1, description="Raw JD text to classify")


class JdLabelResponse(BaseModel):
    job_type: JobType
    sub_type: str
    level: Level
    locale: Locale
    channel: Channel
    reasoning: str
    confidence: float = Field(..., ge=0.0, le=1.0)


class JdAnalyzeRequest(BaseModel):
    jd_text: str = Field(..., min_length=1)


class JdAnalyzeResponse(BaseModel):
    char_length: int
    language: Locale
    has_years_requirement: bool
    estimated_salary_range: str | None = None
    keywords: list[str]
