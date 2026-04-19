"""Skill-routing decision router — stub responses."""
from __future__ import annotations

from fastapi import APIRouter

from app.routers.jd import label_jd
from app.schemas.jd import JdLabelRequest
from app.schemas.routing import RoutingRequest, RoutingResponse

router = APIRouter(prefix="/routing", tags=["Routing"])

# Deterministic skill mapping (mirrors knowledge-base skill_deriver logic)
_EXPECTED: dict[str, list[str]] = {
    "tech":    ["github_scan", "portfolio_check", "coding_challenge"],
    "product": ["product_case", "interview_rag"],
    "design":  ["portfolio_check", "design_challenge"],
    "ops":     ["interview_rag"],
    "mgmt":    ["interview_rag", "leadership_case"],
}
_CAMPUS_EXTRA = ["campus_screening"]
_FORBIDDEN_SOCIAL = ["campus_screening"]


@router.post("/decide", response_model=RoutingResponse, summary="Decide skill-routing for a JD")
async def decide_routing(req: RoutingRequest) -> RoutingResponse:
    """
    Given a JD (and optional resume), return which KB skills to invoke.

    **Stub**: delegates to `POST /jd/label` for classification, then applies
    the deterministic skill-mapping table.
    """
    label = await label_jd(JdLabelRequest(jd_text=req.jd_text))

    expected = list(_EXPECTED.get(label.job_type, ["interview_rag"]))
    forbidden: list[str] = []

    if label.channel == "campus":
        expected = expected + _CAMPUS_EXTRA
        forbidden = []
    else:
        forbidden = list(_FORBIDDEN_SOCIAL)

    if label.level in ("senior", "lead"):
        if "coding_challenge" not in expected:
            expected.append("tech_deep_dive")

    return RoutingResponse(
        job_type=label.job_type,
        sub_type=label.sub_type,
        level=label.level,
        locale=label.locale,
        channel=label.channel,
        expected_skills=expected,
        forbidden_skills=forbidden,
        confidence=label.confidence,
    )
