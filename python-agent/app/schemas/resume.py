"""Pydantic schemas for resume analysis endpoints."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

EducationLevel = Literal["high_school", "associate", "bachelor", "master", "phd", "unknown"]


class ResumeAnalyzeRequest(BaseModel):
    resume_text: str = Field(..., min_length=1, description="Plain-text resume content")


class ResumeAnalyzeResponse(BaseModel):
    skills: list[str]
    experience_years: int = Field(..., ge=0)
    education_level: EducationLevel
    language: Literal["zh", "en"]
    summary: str
