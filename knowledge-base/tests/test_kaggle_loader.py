"""
Tests for the Kaggle interview dataset loader.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from kb_builder.sources.kaggle_loader import KaggleInterviewLoader, _make_id, _resolve_column


class TestResolveColumn:
    def test_finds_first_candidate(self) -> None:
        df = pd.DataFrame({"question": ["q1"], "answer": ["a1"]})
        assert _resolve_column(df, ["question", "Question"]) == "question"

    def test_finds_second_candidate(self) -> None:
        df = pd.DataFrame({"Question": ["q1"], "Answer": ["a1"]})
        assert _resolve_column(df, ["question", "Question"]) == "Question"

    def test_returns_none_if_not_found(self) -> None:
        df = pd.DataFrame({"foo": ["bar"]})
        assert _resolve_column(df, ["question", "Question"]) is None


class TestMakeId:
    def test_deterministic(self) -> None:
        assert _make_id("test", 5) == _make_id("test", 5)

    def test_different_inputs_give_different_ids(self) -> None:
        assert _make_id("test", 5) != _make_id("test", 6)
        assert _make_id("a", 0) != _make_id("b", 0)

    def test_length_12(self) -> None:
        assert len(_make_id("test", 0)) == 12


class TestKaggleLoader:
    def _write_temp_config(self, tmpdir: str) -> Path:
        config_content = f"""
github_repos: []
kaggle_datasets:
  - name: "test/test-dataset"
    expected_file: "test_interviews.csv"
    content_type: "qa_pairs"
    column_mapping:
      question: ["question"]
      answer: ["answer"]
    default_company: "unknown"
    default_position: "software_engineer"

hf_datasets: []
ingestion_targets:
  total_raw: 500
  synthetic_max: 80
qa_merge_window:
  min: 3
  max: 5
"""
        config_path = Path(tmpdir) / "interview_sources.yaml"
        config_path.write_text(config_content, encoding="utf-8")
        return config_path

    def _write_temp_csv(self, tmpdir: str) -> Path:
        data_dir = Path(tmpdir) / "test-dataset"
        data_dir.mkdir()
        csv_path = data_dir / "test_interviews.csv"
        rows = [
            {"question": f"What is question {i}?", "answer": f"Answer {i}: detailed explanation here."}
            for i in range(30)
        ]
        pd.DataFrame(rows).to_csv(csv_path, index=False)
        return csv_path

    def test_loads_csv_and_yields_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = self._write_temp_config(tmpdir)
            csv_path = self._write_temp_csv(tmpdir)
            kaggle_root = csv_path.parent.parent

            loader = KaggleInterviewLoader(
                config_path=config_path,
                kaggle_root=kaggle_root,
            )
            records = loader.ingest()

        assert len(records) >= 1
        assert all(r.source == "kaggle_qa" for r in records)

    def test_missing_file_skipped(self, capsys) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = self._write_temp_config(tmpdir)
            # Don't write the CSV — should skip gracefully
            loader = KaggleInterviewLoader(
                config_path=config_path,
                kaggle_root=Path(tmpdir),
            )
            records = loader.ingest()

        assert records == []
        captured = capsys.readouterr()
        assert "kaggle datasets download" in captured.out

    def test_record_has_min_length(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = self._write_temp_config(tmpdir)
            csv_path = self._write_temp_csv(tmpdir)
            kaggle_root = csv_path.parent.parent
            loader = KaggleInterviewLoader(
                config_path=config_path,
                kaggle_root=kaggle_root,
            )
            records = loader.ingest()

        for r in records:
            assert len(r.raw_text) >= 100
