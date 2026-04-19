"""Tests for quality/stratified_sampler.py."""
import json
import random
from pathlib import Path

import pytest
import yaml

from kb_builder.quality.stratified_sampler import run_sampling

_CATEGORIES = ["tech", "product", "design", "ops", "mgmt"]
_SOURCES = ["zhilian_2025", "zhilian_2024", "itjobs"]


def _make_record(jd_id: str, source: str, category: str) -> dict:
    return {
        "jd_id": jd_id,
        "source": source,
        "source_url": None,
        "crawled_at": "2025-01-01T00:00:00+00:00",
        "company": f"Company_{jd_id}",
        "job_title": f"Title_{category}",
        "location": "Beijing",
        "jd_text": "x" * 300,
        "char_length": 300,
        "language": "zh",
        "category": category,
    }


@pytest.fixture
def large_input(tmp_path: Path) -> Path:
    """Write 1000 records: ~333 per source, ~200 per category."""
    rng = random.Random(0)
    records = []
    idx = 0
    for src in _SOURCES:
        for cat in _CATEGORIES:
            for _ in range(66):  # 66 × 5 × 3 = 990 ≈ 1000
                records.append(_make_record(f"id{idx:05d}", src, cat))
                idx += 1

    rng.shuffle(records)
    p = tmp_path / "jd_clean_full.jsonl"
    with open(p, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return p


@pytest.fixture
def sampling_config(tmp_path: Path) -> Path:
    cfg = {
        "sampling": {
            "total": 500,
            "per_category_min": 80,
            "per_category_max": 120,
            "per_source_min": 50,
            "categories": _CATEGORIES,
            "random_seed": 42,
        }
    }
    p = tmp_path / "field_mapping.yaml"
    p.write_text(yaml.dump(cfg), encoding="utf-8")
    return p


def test_output_count_in_range(large_input: Path, sampling_config: Path, tmp_path: Path):
    output = tmp_path / "jd_clean.jsonl"
    report = run_sampling(large_input, output, sampling_config)
    assert 500 <= report["output_count"] <= 600


def test_per_category_within_bounds(large_input: Path, sampling_config: Path, tmp_path: Path):
    output = tmp_path / "jd_clean.jsonl"
    report = run_sampling(large_input, output, sampling_config)
    per_cat = report["per_category"]
    for cat in _CATEGORIES:
        count = per_cat.get(cat, 0)
        assert 80 <= count <= 120, f"Category {cat} has {count} records (expected 80-120)"


def test_per_source_min(large_input: Path, sampling_config: Path, tmp_path: Path):
    output = tmp_path / "jd_clean.jsonl"
    report = run_sampling(large_input, output, sampling_config)
    per_src = report["per_source"]
    for src in _SOURCES:
        count = per_src.get(src, 0)
        assert count >= 50, f"Source {src} has {count} records (expected >= 50)"


def test_output_file_written(large_input: Path, sampling_config: Path, tmp_path: Path):
    output = tmp_path / "jd_clean.jsonl"
    run_sampling(large_input, output, sampling_config)
    assert output.exists()
    lines = output.read_text(encoding="utf-8").splitlines()
    assert len(lines) >= 500


def test_sampling_report_written(large_input: Path, sampling_config: Path, tmp_path: Path):
    output = tmp_path / "jd_clean.jsonl"
    run_sampling(large_input, output, sampling_config)
    report_path = tmp_path / "jd_clean_sampling_report.json"
    assert report_path.exists()
    report = json.loads(report_path.read_text())
    assert "output_count" in report
    assert "per_category" in report
    assert "per_source" in report


def test_no_duplicates(large_input: Path, sampling_config: Path, tmp_path: Path):
    output = tmp_path / "jd_clean.jsonl"
    run_sampling(large_input, output, sampling_config)
    ids = [json.loads(line)["jd_id"] for line in output.read_text().splitlines()]
    assert len(ids) == len(set(ids)), "Duplicate jd_ids found in output"


def test_reproducible(large_input: Path, sampling_config: Path, tmp_path: Path):
    """Same seed → same output."""
    out1 = tmp_path / "run1.jsonl"
    out2 = tmp_path / "run2.jsonl"
    run_sampling(large_input, out1, sampling_config)
    run_sampling(large_input, out2, sampling_config)
    ids1 = [json.loads(l)["jd_id"] for l in out1.read_text().splitlines()]
    ids2 = [json.loads(l)["jd_id"] for l in out2.read_text().splitlines()]
    assert ids1 == ids2


def test_empty_input(sampling_config: Path, tmp_path: Path):
    empty = tmp_path / "empty.jsonl"
    empty.write_text("")
    output = tmp_path / "out.jsonl"
    report = run_sampling(empty, output, sampling_config)
    assert report["output_count"] == 0
    assert report["underfilled_categories"] == _CATEGORIES
