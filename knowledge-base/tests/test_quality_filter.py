"""
Tests for the quality filter.
"""

from __future__ import annotations

import pytest

from kb_builder.schema import InterviewTurn, StructuredInterview
from kb_builder.structurizing.quality_filter import filter_interviews
from tests.fixtures.interview_fixtures import (
    make_structured_interview,
    make_turns,
)


def _make_unique_interview(
    idx: int,
    source: str = "github_md",
    source_url: str | None = None,
    quality_score: float = 0.85,
) -> StructuredInterview:
    """Create a structured interview with unique turn content."""
    turns = [
        InterviewTurn(turn_id=1, role="interviewer", content=f"请自我介绍 #{idx}", stage="intro"),
        InterviewTurn(turn_id=2, role="candidate", content=f"我是候选人{idx}，主要做前端", stage="intro"),
        InterviewTurn(turn_id=3, role="interviewer", content=f"介绍你的项目 {idx}", stage="project_deep_dive"),
        InterviewTurn(turn_id=4, role="candidate", content=f"做了项目{idx}，基于React", stage="project_deep_dive"),
        InterviewTurn(turn_id=5, role="interviewer", content=f"技术问题{idx}：React Hooks？", stage="tech_qa"),
        InterviewTurn(turn_id=6, role="candidate", content=f"答案{idx}：useState等", stage="tech_qa"),
    ]
    return make_structured_interview(
        interview_id=f"id{idx:03d}",
        turns=turns,
        source=source,
        source_url=source_url,
        quality_score=quality_score,
    )


class TestQualityFilter:
    def test_all_valid_passes(self) -> None:
        # Use source="kaggle_qa" to avoid repo-cap interference from same source_url
        records = [_make_unique_interview(i, source="kaggle_qa") for i in range(10)]
        filtered, stats = filter_interviews(records)
        assert len(filtered) == 10
        assert stats.total_in == 10
        assert stats.total_out == 10

    def test_drops_insufficient_turns(self) -> None:
        # Pydantic enforces min=4 turns; test filtering with min_turns=7
        bad = _make_unique_interview(998)  # has exactly 6 turns
        good = _make_unique_interview(999)
        records = [good, bad]
        # Filter at 7 turns — both should be dropped, but let's test one passes one drops
        # Actually 6 turns fails min_turns=7 threshold
        filtered, stats = filter_interviews(records, min_turns=7)
        assert stats.dropped_turns == 2  # both have 6 turns < 7
        assert len(filtered) == 0

    def test_drops_missing_stage_coverage(self) -> None:
        # Force invalid stage_labels using model_copy (bypass validator for filter test)
        rec = _make_unique_interview(1, source="kaggle_qa")
        bad = rec.model_copy(update={"stage_labels": ["intro", "tech_qa"]})  # missing project_deep_dive
        good = _make_unique_interview(2, source="kaggle_qa")
        records = [bad, good]
        filtered, stats = filter_interviews(records)
        assert stats.dropped_stage == 1

    def test_drops_low_quality(self) -> None:
        bad = _make_unique_interview(3, source="kaggle_qa", quality_score=0.3)
        good = _make_unique_interview(4, source="kaggle_qa")
        records = [bad, good]
        filtered, stats = filter_interviews(records, min_quality=0.5)
        assert stats.dropped_quality == 1

    def test_drops_empty_company(self) -> None:
        good = _make_unique_interview(5, source="kaggle_qa")
        bad = good.model_copy(update={"company": ""})
        records = [bad, good]
        filtered, stats = filter_interviews(records)
        assert stats.dropped_company == 1

    def test_deduplication(self) -> None:
        rec = _make_unique_interview(10, source="kaggle_qa")
        duplicate = rec.model_copy()
        records = [rec, duplicate]
        filtered, stats = filter_interviews(records)
        assert len(filtered) <= 1
        assert stats.dropped_dedup >= 1

    def test_synthetic_cap_absolute(self) -> None:
        # 50 synthetic + 50 real = 100 total
        # With synthetic_cap=0.20, max_synthetic = int(100*0.20) = 20
        synthetic = [_make_unique_interview(i, source="synthetic") for i in range(50)]
        real = [_make_unique_interview(100 + i, source="kaggle_qa") for i in range(50)]
        records = synthetic + real
        filtered, stats = filter_interviews(records, synthetic_cap=0.20)
        synthetic_out = sum(1 for r in filtered if r.source == "synthetic")
        # Cap is int(100 * 0.20) = 20
        assert synthetic_out <= 20

    def test_repo_cap_absolute(self) -> None:
        # 60 from repoA + 40 from repoB = 100 total
        # With repo_cap=0.30, max_per_repo = int(100*0.30) = 30
        repo_a = [
            _make_unique_interview(
                i,
                source_url="https://github.com/owner/repoA/blob/abc/file.md",
            )
            for i in range(60)
        ]
        repo_b = [
            _make_unique_interview(
                100 + i,
                source_url="https://github.com/owner/repoB/blob/abc/file.md",
            )
            for i in range(40)
        ]
        records = repo_a + repo_b
        filtered, stats = filter_interviews(records, repo_cap=0.30)
        a_count = sum(1 for r in filtered if "repoA" in (r.source_url or ""))
        # Cap is int(100 * 0.30) = 30
        assert a_count <= 30

    def test_stats_fields_nonzero(self) -> None:
        # Filter at min_turns=7 to cause dropped_turns; use low quality_score for dropped_quality
        bad_quality = _make_unique_interview(200, source="kaggle_qa", quality_score=0.1)
        good = _make_unique_interview(201, source="kaggle_qa")
        _, stats = filter_interviews([bad_quality, good], min_quality=0.5)
        assert stats.dropped_quality >= 1
