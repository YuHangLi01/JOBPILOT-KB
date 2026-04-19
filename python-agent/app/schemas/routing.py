"""Pydantic schemas for skill-routing endpoints."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class RoutingRequest(BaseModel):
    jd_text: str = Field(..., min_length=1)
    resume_text: str | None = Field(None, description="Optional resume for candidate-aware routing")


class RoutingResponse(BaseModel):
    job_type: str
    sub_type: str
    level: Literal["junior", "middle", "senior", "lead"]
    locale: Literal["zh", "en"]
    channel: Literal["social", "campus"]
    expected_skills: list[str]
    forbidden_skills: list[str]
    confidence: float = Field(..., ge=0.0, le=1.0)


class HealthResponse(BaseModel):
    status: Literal["ok", "error"]
    version: str
