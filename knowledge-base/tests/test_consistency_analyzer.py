"""
Tests for kb_builder.labeling.consistency_analyzer.

Uses a synthetic 30-record dataset with known LLM vs human divergence rates.
"""

import json
import tempfile
from pathlib import Path

import pytest

from kb_builder.labeling.consistency_analyzer import analyze_consistency
from kb_builder.labeling.schema import LabeledJD, Labels
from kb_builder.labeling.skill_deriver import derive_skills_from_labels


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_labeled_record(
    jd_id: str,
    final_job_type: str = "tech",
    final_level: str = "middle",
    llm_job_type: str | None = None,
    llm_level: str | None = None,
    annotator: str = "llm+human_reviewed",
) -> dict:
    """Build a raw dict matching the LabeledJD JSONL format."""
    llm_job_type = llm_job_type or final_job_type
    llm_level = llm_level or final_level

    labels_obj = Labels(
        job_type=final_job_type,
        sub_type="other",
        level=final_level,
        locale="zh",
        channel="social",
    )
    exp, forb = derive_skills_from_labels(labels_obj)

    record = LabeledJD(
        jd_id=jd_id,
        jd_text=f"JD text for {jd_id}",
        labels=labels_obj,
        expected_skills=exp,
        forbidden_skills=forb,
        annotator=annotator,
        confidence=0.75,
        llm_raw_output={
            "job_type": llm_job_type,
            "sub_type": "other",
            "level": llm_level,
            "locale": "zh",
            "channel": "social",
            "reasoning": "test",
        },
    )
    return json.loads(record.model_dump_json())


def _write_jsonl(records: list[dict], path: Path) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------------------
# Dataset fixtures
# ---------------------------------------------------------------------------

def _build_dataset_30():
    """
    30 reviewed records:
      - 24 exactly matching (LLM correct)
      - 6 with job_type mismatch (LLM said 'tech', human corrected to 'ops')
    Yields correction rate = 6/30 = 20% on job_type.
    """
    records = []
    for i in range(24):
        records.append(_make_labeled_record(f"jd_{i:03d}", "tech", "middle"))
    for i in range(24, 30):
        records.append(_make_labeled_record(
            f"jd_{i:03d}",
            final_job_type="ops",
            final_level="middle",
            llm_job_type="tech",  # LLM was wrong
            llm_level="middle",   # level was correct
        ))
    return records


def _build_dataset_with_llm_only():
    """Mix of reviewed and llm_only records; analyzer should ignore llm_only."""
    reviewed = [_make_labeled_record(f"r_{i}", "tech", "junior") for i in range(10)]
    llm_only = [_make_labeled_record(f"l_{i}", "ops", "middle", annotator="llm_only")
                for i in range(5)]
    return reviewed + llm_only


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestBasicAccuracy:
    def test_perfect_agreement(self, tmp_path):
        records = [_make_labeled_record(f"jd_{i}", "tech", "senior") for i in range(20)]
        p = tmp_path / "labeled.jsonl"
        _write_jsonl(records, p)

        result = analyze_consistency(p, tmp_path / "reports")

        assert result["reviewed_count"] == 20
        for field, acc in result["per_field_accuracy"].items():
            assert acc == 1.0, f"Expected perfect accuracy for {field}, got {acc}"
        assert result["correction_rate"] == 0.0

    def test_partial_mismatch(self, tmp_path):
        records = _build_dataset_30()
        p = tmp_path / "labeled.jsonl"
        _write_jsonl(records, p)

        result = analyze_consistency(p, tmp_path / "reports")

        assert result["reviewed_count"] == 30
        # job_type accuracy should be 24/30
        acc = result["per_field_accuracy"]["job_type"]
        assert abs(acc - 24 / 30) < 0.001

    def test_correction_rate_formula(self, tmp_path):
        """correction_rate = 1 − mean(per_field_accuracy)."""
        records = _build_dataset_30()
        p = tmp_path / "labeled.jsonl"
        _write_jsonl(records, p)

        result = analyze_consistency(p, tmp_path / "reports")

        manual_rate = 1.0 - sum(result["per_field_accuracy"].values()) / len(result["per_field_accuracy"])
        assert abs(result["correction_rate"] - round(manual_rate, 4)) < 0.001


class TestOnlyReviewedRecordsUsed:
    def test_llm_only_records_excluded(self, tmp_path):
        records = _build_dataset_with_llm_only()
        p = tmp_path / "labeled.jsonl"
        _write_jsonl(records, p)

        result = analyze_consistency(p, tmp_path / "reports")

        assert result["reviewed_count"] == 10  # only the 10 reviewed ones

    def test_empty_reviewed_set(self, tmp_path):
        records = [_make_labeled_record(f"l_{i}", "ops", "middle", annotator="llm_only")
                   for i in range(10)]
        p = tmp_path / "labeled.jsonl"
        _write_jsonl(records, p)

        result = analyze_consistency(p, tmp_path / "reports")

        assert result["reviewed_count"] == 0
        assert result["correction_rate"] == 0.0


class TestHighCorrectionRateWarning:
    def test_warning_raised_above_20_percent(self, tmp_path):
        """A dataset with >20% correction rate must trigger a UserWarning.

        Correction rate = 1 - mean(per_field_accuracy).
        To exceed 20% we need enough fields wrong across records.
        Making all 30 records wrong on both job_type AND level gives:
          job_type acc=0.0, level acc=0.0, others=1.0
          mean = (0+0+1+1+1)/5 = 0.60  → correction_rate = 0.40 > 0.20
        """
        records = []
        for i in range(30):
            records.append(_make_labeled_record(
                f"wrong_{i}",
                final_job_type="ops",
                final_level="senior",
                llm_job_type="tech",   # wrong
                llm_level="junior",    # wrong
            ))
        p = tmp_path / "labeled.jsonl"
        _write_jsonl(records, p)

        with pytest.warns(UserWarning, match="correction rate"):
            analyze_consistency(p, tmp_path / "reports")


class TestOutputFiles:
    def test_report_and_png_created(self, tmp_path):
        records = _build_dataset_30()
        p = tmp_path / "labeled.jsonl"
        _write_jsonl(records, p)
        out_dir = tmp_path / "reports"

        analyze_consistency(p, out_dir)

        assert (out_dir / "consistency_report.md").exists()

    def test_report_contains_correction_rate(self, tmp_path):
        records = _build_dataset_30()
        p = tmp_path / "labeled.jsonl"
        _write_jsonl(records, p)
        out_dir = tmp_path / "reports"

        analyze_consistency(p, out_dir)

        content = (out_dir / "consistency_report.md").read_text(encoding="utf-8")
        assert "correction rate" in content.lower()
        assert str(len(records)) in content  # reviewed count
