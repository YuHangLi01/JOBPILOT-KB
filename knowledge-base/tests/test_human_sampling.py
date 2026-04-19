"""
Tests for human sampling and review export.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from kb_builder.structurizing.human_sampling import (
    compute_audit_score,
    export_review_markdown,
    stratified_sample,
)
from tests.fixtures.interview_fixtures import make_raw_interview, make_structured_interview


class TestStratifiedSample:
    def _make_records(self, n: int, source: str = "github_md", prefix: str = "g") -> list:
        return [
            make_structured_interview(
                interview_id=f"{prefix}{i:03d}",
                source=source,
            )
            for i in range(n)
        ]

    def test_returns_n_records(self) -> None:
        records = self._make_records(100)
        samples = stratified_sample(records, n=30)
        assert len(samples) == 30

    def test_proportional_to_source(self) -> None:
        github = self._make_records(60, "github_md", "g")
        kaggle = self._make_records(20, "kaggle_qa", "k")
        synthetic = self._make_records(20, "synthetic", "s")
        samples = stratified_sample(github + kaggle + synthetic, n=30)
        github_count = sum(1 for r in samples if r.source == "github_md")
        assert github_count >= 10  # should be roughly 60% of 30

    def test_fewer_than_n_records(self) -> None:
        records = self._make_records(10)
        samples = stratified_sample(records, n=30)
        assert len(samples) == 10

    def test_reproducible_with_seed(self) -> None:
        records = self._make_records(100)
        s1 = stratified_sample(records, n=30, seed=42)
        s2 = stratified_sample(records, n=30, seed=42)
        ids1 = [r.interview_id for r in s1]
        ids2 = [r.interview_id for r in s2]
        assert ids1 == ids2


class TestExportReviewMarkdown:
    def test_export_creates_file(self) -> None:
        samples = [
            make_structured_interview(interview_id=f"s{i:02d}")
            for i in range(5)
        ]
        raw_lookup = {
            f"s{i:02d}": make_raw_interview(interview_id=f"s{i:02d}")
            for i in range(5)
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "review.md"
            export_review_markdown(samples, raw_lookup, output)
            assert output.exists()
            content = output.read_text(encoding="utf-8")
            assert "Human Judgment" in content
            assert "字节跳动" in content

    def test_export_contains_all_records(self) -> None:
        samples = [
            make_structured_interview(interview_id=f"t{i:02d}")
            for i in range(3)
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "review.md"
            export_review_markdown(samples, {}, output)
            content = output.read_text(encoding="utf-8")
            for i in range(3):
                assert f"t{i:02d}" in content


class TestComputeAuditScore:
    def test_all_pass(self) -> None:
        results = {"a": "pass", "b": "pass", "c": "pass"}
        score, counts = compute_audit_score(results)
        assert score == 1.0
        assert counts["pass"] == 3

    def test_mixed_results(self) -> None:
        results = {"a": "pass", "b": "warning", "c": "fail"}
        score, counts = compute_audit_score(results)
        # pass + warning = 2/3
        assert abs(score - 2 / 3) < 0.01

    def test_all_fail(self) -> None:
        results = {"a": "fail", "b": "fail"}
        score, counts = compute_audit_score(results)
        assert score == 0.0

    def test_empty_results(self) -> None:
        score, counts = compute_audit_score({})
        assert score == 0.0
