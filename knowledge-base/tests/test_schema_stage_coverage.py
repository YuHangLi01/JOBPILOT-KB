"""
Tests for StructuredInterview schema — focus on stage_labels validator.
"""

import pytest
from pydantic import ValidationError

from tests.fixtures.interview_fixtures import make_structured_interview, make_turns


class TestStageLabelValidator:
    def test_valid_stage_labels_passes(self) -> None:
        rec = make_structured_interview(stage_labels=["intro", "project_deep_dive", "tech_qa"])
        assert set(rec.stage_labels) >= {"intro", "project_deep_dive", "tech_qa"}

    def test_missing_intro_raises(self) -> None:
        with pytest.raises(ValidationError, match="stage_labels must cover"):
            make_structured_interview(stage_labels=["project_deep_dive", "tech_qa"])

    def test_missing_project_deep_dive_raises(self) -> None:
        with pytest.raises(ValidationError, match="stage_labels must cover"):
            make_structured_interview(stage_labels=["intro", "tech_qa"])

    def test_missing_tech_qa_raises(self) -> None:
        with pytest.raises(ValidationError, match="stage_labels must cover"):
            make_structured_interview(stage_labels=["intro", "project_deep_dive"])

    def test_all_stages_accepted(self) -> None:
        all_stages = ["intro", "project_deep_dive", "tech_qa", "scenario", "reverse", "closing"]
        rec = make_structured_interview(stage_labels=all_stages)
        assert len(rec.stage_labels) == 6

    def test_minimum_4_turns_enforced(self) -> None:
        with pytest.raises(ValidationError):
            make_structured_interview(turns=make_turns(count=3, include_all_stages=False))

    def test_quality_score_bounds(self) -> None:
        with pytest.raises(ValidationError):
            make_structured_interview(quality_score=1.5)
        with pytest.raises(ValidationError):
            make_structured_interview(quality_score=-0.1)

    def test_valid_outcomes(self) -> None:
        for outcome in ("offer", "rejected", "pending", "withdrew", "unknown"):
            rec = make_structured_interview(outcome=outcome)
            assert rec.outcome == outcome

    def test_raw_interview_min_length(self) -> None:
        from kb_builder.schema import RawInterview
        from datetime import UTC, datetime

        with pytest.raises(ValidationError):
            RawInterview(
                interview_id="abc",
                source="github_md",
                crawled_at=datetime.now(UTC),
                raw_text="too short",
            )

    def test_raw_interview_valid(self) -> None:
        from tests.fixtures.interview_fixtures import make_raw_interview
        rec = make_raw_interview()
        assert rec.source == "github_md"
        assert len(rec.raw_text) >= 100
