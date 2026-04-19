"""
HuggingFace dataset loader for interview corpora.

Uses the `datasets` library to stream / load configured HF datasets.
Each dataset may have multiple text field candidates; the first one found
in the actual dataset schema is used.

If filter_keywords are configured, only rows where the text field contains
at least one keyword are kept.
"""

from __future__ import annotations

import hashlib
import random
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog
import yaml

from kb_builder.schema import RawInterview

log = structlog.get_logger()

_DEFAULT_CONFIG = Path("configs/interview_sources.yaml")


def _make_id(dataset_name: str, idx: int) -> str:
    raw = f"hf_qa|{dataset_name}|{idx}"
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


class HFInterviewLoader:
    def __init__(self, config_path: Path = _DEFAULT_CONFIG) -> None:
        self.config_path = config_path
        raw_config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        self.datasets_cfg: list[dict[str, Any]] = raw_config.get("hf_datasets", [])

    def ingest(self, seed: int = 42) -> list[RawInterview]:
        """Ingest all configured HF datasets."""
        try:
            import datasets as hf_datasets
        except ImportError:
            log.error(
                "hf_loader.missing_dependency",
                hint="Install with: pip install datasets",
            )
            return []

        results: list[RawInterview] = []
        for ds_cfg in self.datasets_cfg:
            records = self._load_one(ds_cfg, hf_datasets, seed=seed)
            results.extend(records)
        return results

    def _load_one(
        self,
        ds_cfg: dict[str, Any],
        hf_datasets: Any,
        seed: int = 42,
    ) -> list[RawInterview]:
        name: str = ds_cfg["name"]
        split: str = ds_cfg.get("split", "train")
        text_candidates: list[str] = ds_cfg.get("text_field_candidates", ["text"])
        filter_keywords: list[str] = ds_cfg.get("filter_keywords", [])
        max_samples: int | None = ds_cfg.get("max_samples")

        log.info("hf_loader.loading", dataset=name, split=split)
        try:
            dataset = hf_datasets.load_dataset(name, split=split, trust_remote_code=True)
        except Exception as exc:
            log.error("hf_loader.load_failed", dataset=name, error=str(exc))
            return []

        # Determine text extraction strategy
        combine_fields: list[str] = ds_cfg.get("combine_fields", [])

        # Check if combine_fields are all available
        use_combine = bool(combine_fields) and all(
            f in dataset.column_names for f in combine_fields
        )

        # Find first available text field (fallback when not combining)
        text_field: str | None = None
        if not use_combine:
            for candidate in text_candidates:
                if candidate in dataset.column_names:
                    text_field = candidate
                    break

        if not use_combine and text_field is None:
            log.warning(
                "hf_loader.no_text_field",
                dataset=name,
                available=dataset.column_names,
            )
            return []

        # Build filter regex if needed
        filter_re: re.Pattern | None = None
        if filter_keywords:
            pattern = "|".join(re.escape(kw) for kw in filter_keywords)
            filter_re = re.compile(pattern, re.IGNORECASE)

        # Collect matching rows
        rows: list[str] = []
        for row in dataset:
            if use_combine:
                parts = [str(row.get(f, "")).strip() for f in combine_fields]
                text = "\n".join(p for p in parts if p)
            else:
                text = str(row.get(text_field, "")).strip()  # type: ignore[arg-type]

            if not text or len(text) < 50:
                continue
            if filter_re and not filter_re.search(text):
                continue
            rows.append(text)

        # Shuffle and cap
        rng = random.Random(seed)
        rng.shuffle(rows)
        if max_samples:
            rows = rows[:max_samples]

        # Special handling: extract company from "company" column when available
        company_col = "company" if "company" in (dataset.column_names or []) else None

        results: list[RawInterview] = []
        for idx, text in enumerate(rows):
            if len(text) < 100:
                continue
            results.append(
                RawInterview(
                    interview_id=_make_id(name, idx),
                    source="hf_qa",
                    source_url=f"https://huggingface.co/datasets/{name}",
                    source_repo=name,
                    crawled_at=datetime.now(UTC),
                    title=None,
                    company_hint=None,
                    position_hint=None,
                    raw_text=text[:3000],  # cap at 3000 chars
                )
            )

        log.info("hf_loader.done", dataset=name, yielded=len(results))
        return results
