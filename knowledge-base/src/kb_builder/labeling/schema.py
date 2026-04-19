"""
Annotation schema for the JD labeling pipeline.

LabeledJD is the final output record — it carries:
  - the original jd_id / jd_text from CleanJD
  - structured labels (job_type, sub_type, level, locale, channel)
  - auto-derived expected_skills and forbidden_skills
  - confidence score and annotator provenance
  - the raw LLM output for auditability
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Label fields
# ---------------------------------------------------------------------------

JobType = Literal["tech", "product", "design", "ops", "mgmt"]
Level = Literal["junior", "middle", "senior", "lead"]
Locale = Literal["zh", "en"]
Channel = Literal["social", "campus"]

# Controlled sub_type vocabularies (informational; not enforced as Literal
# so new values don't break deserialization from LLM output).
SUB_TYPE_BY_JOB_TYPE: dict[str, list[str]] = {
    "tech": ["frontend", "backend", "fullstack", "algorithm", "data",
             "mobile", "test", "devops", "security", "embedded", "other"],
    "product": ["pm", "growth", "data_product", "other"],
    "design": ["ui", "ux", "visual", "interaction", "other"],
    "ops": ["content", "growth", "bd", "marketing", "hr", "finance", "other"],
    "mgmt": ["tech_lead", "product_lead", "executive", "other"],
}


class Labels(BaseModel):
    job_type: JobType
    sub_type: str = Field(
        description="Fine-grained sub-category; see SUB_TYPE_BY_JOB_TYPE for controlled vocab"
    )
    level: Level
    locale: Locale
    channel: Channel


# ---------------------------------------------------------------------------
# Full labeled record
# ---------------------------------------------------------------------------

class LabeledJD(BaseModel):
    jd_id: str
    jd_text: str

    labels: Labels
    expected_skills: list[str]
    forbidden_skills: list[str]

    annotator: Literal["llm_only", "llm+human_reviewed"]
    confidence: float = Field(ge=0.0, le=1.0)
    llm_raw_output: dict
    review_notes: Optional[str] = None


# ---------------------------------------------------------------------------
# Safe defaults used when LLM output is unparseable
# ---------------------------------------------------------------------------

DEFAULT_LABELS = Labels(
    job_type="ops",
    sub_type="other",
    level="middle",
    locale="zh",
    channel="social",
)
