"""Tests for loaders/streaming.py."""
import csv
from pathlib import Path

import pytest
from kb_builder.loaders.streaming import stream_rows, _build_rename_map


COLUMN_MAPPING = {
    "company": ["公司名称", "company"],
    "job_title": ["岗位名", "job_title", "title"],
    "description": ["岗位描述", "description", "desc"],
    "location": ["工作地区", "location"],
}


@pytest.fixture
def mini_csv(tmp_path: Path) -> Path:
    """Create a small CSV with Chinese column names."""
    p = tmp_path / "test_jobs.csv"
    with open(p, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["公司名称", "岗位名", "工作地区", "岗位描述"])
        for i in range(10):
            writer.writerow([
                f"公司{i}",
                f"岗位{i}",
                "北京",
                f"岗位职责{i}：负责系统架构设计和开发，参与核心功能研发，保障系统稳定运行。" * 3,
            ])
    return p


@pytest.fixture
def mini_csv_en(tmp_path: Path) -> Path:
    """Create a small CSV with English column names."""
    p = tmp_path / "test_jobs_en.csv"
    with open(p, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["company", "job_title", "location", "description"])
        for i in range(5):
            writer.writerow([
                f"Company{i}",
                f"Engineer{i}",
                "Beijing",
                (
                    f"Job responsibilities {i}: responsible for system architecture and "
                    f"development, maintain code quality, collaborate with team members. "
                    f"Requirements: proficiency in Python and Java, 3+ years experience."
                ),
            ])
    return p


def test_stream_csv_basic(mini_csv: Path):
    rows = list(stream_rows(mini_csv, COLUMN_MAPPING))
    assert len(rows) == 10
    for row in rows:
        assert "company" in row
        assert "job_title" in row
        assert "description" in row


def test_stream_csv_prefilter(mini_csv: Path):
    """Short descriptions should be filtered out."""
    import csv as csv_mod
    p = mini_csv.parent / "test_short.csv"
    with open(p, "w", encoding="utf-8", newline="") as f:
        writer = csv_mod.writer(f)
        writer.writerow(["公司名称", "岗位名", "工作地区", "岗位描述"])
        writer.writerow(["公司A", "岗位A", "上海", "短描述"])  # too short
        writer.writerow(["公司B", "岗位B", "上海", "岗位职责：负责系统架构设计和开发，参与核心功能研发，保障系统稳定运行。" * 3])
    rows = list(stream_rows(p, COLUMN_MAPPING, prefilter_desc_min_length=50))
    assert len(rows) == 1
    assert rows[0]["company"] == "公司B"


def test_stream_csv_max_rows(mini_csv: Path):
    rows = list(stream_rows(mini_csv, COLUMN_MAPPING, max_rows=3))
    assert len(rows) == 3


def test_stream_csv_english(mini_csv_en: Path):
    rows = list(stream_rows(mini_csv_en, COLUMN_MAPPING))
    assert len(rows) == 5
    assert all("description" in r for r in rows)


def test_stream_xlsx(tmp_path: Path):
    """Test XLSX streaming via openpyxl path."""
    fixtures = Path(__file__).parent / "fixtures" / "mini_zhilian.xlsx"
    if not fixtures.exists():
        pytest.skip("mini_zhilian.xlsx fixture missing")

    mapping = {
        "company": ["企业名称"],
        "job_title": ["招聘岗位"],
        "description": ["职位描述"],
        "location": ["工作城市"],
    }
    rows = list(stream_rows(fixtures, mapping))
    assert len(rows) >= 1
    for row in rows:
        assert "company" in row
        assert "description" in row


def test_build_rename_map():
    source_cols = ["公司名称", "岗位名", "岗位描述", "薪资"]
    rename_map, select_cols = _build_rename_map(source_cols, COLUMN_MAPPING)
    assert rename_map["公司名称"] == "company"
    assert rename_map["岗位名"] == "job_title"
    assert rename_map["岗位描述"] == "description"
    assert "薪资" not in rename_map
    assert set(select_cols) == {"公司名称", "岗位名", "岗位描述"}


def test_unsupported_format(tmp_path: Path):
    p = tmp_path / "test.json"
    p.write_text("{}")
    with pytest.raises(ValueError, match="Unsupported"):
        list(stream_rows(p, COLUMN_MAPPING))
