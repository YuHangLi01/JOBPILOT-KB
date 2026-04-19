"""Tests for loaders/local_loader.py."""
import json
from pathlib import Path

import pytest
import yaml

from kb_builder.schema import RawJD


@pytest.fixture
def mini_config(tmp_path: Path) -> Path:
    """Write a minimal field_mapping.yaml pointing at fixture CSVs."""
    fixtures = Path(__file__).parent / "fixtures"
    cfg = {
        "datasets": {
            "zhilian_test": {
                "file": str(fixtures / "mini_zhilian.csv"),
                "encoding": "utf-8",
                "large_file": False,
                "columns": {
                    "company": ["企业名称"],
                    "job_title": ["招聘岗位"],
                    "description": ["职位描述"],
                    "location": ["工作城市"],
                    "category_hint": ["初级分类"],
                    "publish_date": ["招聘发布日期"],
                },
                "source_tag": "zhilian_2025",
            },
            "itjobs_test": {
                "file": str(fixtures / "mini_itjobs.csv"),
                "encoding": "utf-8",
                "large_file": False,
                "columns": {
                    "company": ["公司名称"],
                    "job_title": ["岗位名"],
                    "description": ["岗位描述"],
                    "location": ["工作地区"],
                    "category_hint": ["检索二级职位类别"],
                    "publish_date": ["发布日期"],
                },
                "source_tag": "itjobs",
            },
        },
        "streaming": {
            "size_threshold_mb": 500,
            "chunk_rows": 50000,
            "prefilter_desc_min_length": 50,
            "max_sample_per_source": 50000,
        },
    }
    config_path = tmp_path / "field_mapping.yaml"
    config_path.write_text(yaml.dump(cfg, allow_unicode=True), encoding="utf-8")
    return config_path


def test_load_all_yields_raw_jds(mini_config: Path):
    from kb_builder.loaders.local_loader import load_all

    records = list(load_all(mini_config))
    assert len(records) > 0
    for r in records:
        assert isinstance(r, RawJD)


def test_load_zhilian_source(mini_config: Path):
    from kb_builder.loaders.local_loader import load_all

    records = list(load_all(mini_config, sources=["zhilian_2025"]))
    assert len(records) == 5  # mini_zhilian.csv has 5 data rows
    for r in records:
        assert r.source == "zhilian_2025"
        assert r.company
        assert r.job_title
        assert r.description


def test_load_itjobs_source(mini_config: Path):
    from kb_builder.loaders.local_loader import load_all

    records = list(load_all(mini_config, sources=["itjobs"]))
    assert len(records) == 5  # mini_itjobs.csv has 5 data rows
    for r in records:
        assert r.source == "itjobs"


def test_category_attached(mini_config: Path):
    """Category should be attached to raw records via _category private attr."""
    from kb_builder.loaders.local_loader import load_all

    records = list(load_all(mini_config, sources=["zhilian_2025"]))
    # At least some records should have a non-None category
    categories = [r.__dict__.get("_category") for r in records]
    non_none = [c for c in categories if c is not None]
    assert len(non_none) > 0, "Expected at least some records with a classified category"


def test_rejected_log_created(mini_config: Path, tmp_path: Path):
    """Rejection log should be created even if empty."""
    from kb_builder.loaders.local_loader import load_all

    # Monkeypatch: use a config pointing at a file with some bad rows
    list(load_all(mini_config))

    fixtures = Path(__file__).parent / "fixtures"
    rejected_dir = fixtures / "_rejected"
    # The rejected dir should exist (created by loader)
    assert rejected_dir.exists()


def test_missing_file_skipped(tmp_path: Path):
    """A dataset pointing to a non-existent file should just be skipped."""
    cfg = {
        "datasets": {
            "ghost": {
                "file": str(tmp_path / "nonexistent.csv"),
                "encoding": "utf-8",
                "large_file": False,
                "columns": {
                    "company": ["企业名称"],
                    "job_title": ["招聘岗位"],
                    "description": ["职位描述"],
                },
                "source_tag": "zhilian_2025",
            }
        },
        "streaming": {"size_threshold_mb": 500, "chunk_rows": 50000,
                      "prefilter_desc_min_length": 50, "max_sample_per_source": 50000},
    }
    config_path = tmp_path / "field_mapping.yaml"
    config_path.write_text(yaml.dump(cfg, allow_unicode=True), encoding="utf-8")

    from kb_builder.loaders.local_loader import load_all

    records = list(load_all(config_path))
    assert records == []
