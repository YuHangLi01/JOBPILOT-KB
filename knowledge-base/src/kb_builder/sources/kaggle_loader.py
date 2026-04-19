"""
Kaggle interview dataset loader.

CSVs must be manually downloaded to:
  data/raw/external/kaggle/<dataset_slug>/

If a file is missing, the loader prints a download command and skips.
QA pairs are grouped into windows of QA_MERGE_WINDOW size → RawInterview.
"""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterator

import pandas as pd
import structlog
import yaml

from kb_builder.schema import RawInterview

log = structlog.get_logger()

_DEFAULT_CONFIG = Path("configs/interview_sources.yaml")
_DEFAULT_KAGGLE_ROOT = Path("data/raw/external/kaggle")
QA_MERGE_MIN = 8
QA_MERGE_MAX = 12


def _make_id(source_name: str, idx: int) -> str:
    raw = f"kaggle_qa|{source_name}|{idx}"
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


def _resolve_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    """Return the first column name from candidates that exists in df."""
    for c in candidates:
        if c in df.columns:
            return c
    return None


def _merge_qa_to_raw_text(
    pairs: list[tuple[str, str]],
    dataset_name: str,
    position: str,
    window_idx: int,
) -> str:
    lines = [f"面试题集锦（来自 Kaggle: {dataset_name}，岗位: {position}）\n"]
    for n, (q, a) in enumerate(pairs, start=1):
        lines.append(f"Q{n}: {q}")
        lines.append(f"A{n}: {a}\n")
    return "\n".join(lines).strip()


class KaggleInterviewLoader:
    def __init__(
        self,
        config_path: Path = _DEFAULT_CONFIG,
        kaggle_root: Path = _DEFAULT_KAGGLE_ROOT,
    ) -> None:
        self.config_path = config_path
        self.kaggle_root = kaggle_root
        raw_config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        self.datasets: list[dict[str, Any]] = raw_config.get("kaggle_datasets", [])
        merge_cfg = raw_config.get("qa_merge_window", {})
        self.merge_min = merge_cfg.get("min", QA_MERGE_MIN)
        self.merge_max = merge_cfg.get("max", QA_MERGE_MAX)

    def ingest(self) -> list[RawInterview]:
        """Ingest all configured Kaggle datasets and return RawInterview records."""
        results: list[RawInterview] = []
        for ds in self.datasets:
            results.extend(list(self._load_dataset(ds)))
        return results

    def _load_dataset(self, ds: dict[str, Any]) -> Iterator[RawInterview]:
        name: str = ds["name"]
        slug = name.split("/")[-1]
        expected_file: str = ds["expected_file"]
        csv_path = self.kaggle_root / slug / expected_file

        if not csv_path.exists():
            log.warning(
                "kaggle_loader.missing_file",
                path=str(csv_path),
                download_cmd=(
                    f"kaggle datasets download -d {name} "
                    f"-p {self.kaggle_root / slug} --unzip"
                ),
            )
            print(
                f"\n[kaggle_loader] Missing file: {csv_path}\n"
                f"  Download with:\n"
                f"    kaggle datasets download -d {name} "
                f"-p {self.kaggle_root / slug} --unzip\n"
            )
            return

        try:
            df = pd.read_csv(csv_path, encoding="utf-8-sig")
        except Exception as exc:
            log.error("kaggle_loader.read_error", path=str(csv_path), error=str(exc))
            return

        col_mapping: dict[str, list[str]] = ds.get("column_mapping", {})
        q_col = _resolve_column(df, col_mapping.get("question", ["question", "Question"]))
        a_col = _resolve_column(df, col_mapping.get("answer", ["answer", "Answer"]))

        if not q_col or not a_col:
            log.error(
                "kaggle_loader.column_not_found",
                dataset=name,
                available=list(df.columns),
            )
            return

        default_company: str = ds.get("default_company", "unknown")
        default_position: str = ds.get("default_position", "general")

        pairs: list[tuple[str, str]] = []
        for _, row in df.iterrows():
            q = str(row.get(q_col, "")).strip()
            a = str(row.get(a_col, "")).strip()
            if len(q) >= 5 and len(a) >= 5:
                pairs.append((q, a))

        window = max(self.merge_min, min(self.merge_max, self.merge_min))
        for w_start in range(0, len(pairs), window):
            chunk = pairs[w_start: w_start + window]
            if len(chunk) < 3:
                continue
            raw_text = _merge_qa_to_raw_text(chunk, name, default_position, w_start)
            if len(raw_text) < 100:
                continue
            record = RawInterview(
                interview_id=_make_id(name, w_start),
                source="kaggle_qa",
                source_url=f"https://www.kaggle.com/datasets/{name}",
                source_repo=name,
                crawled_at=datetime.now(UTC),
                title=f"{default_position} interview questions",
                company_hint=default_company if default_company != "unknown" else None,
                position_hint=default_position,
                raw_text=raw_text,
            )
            yield record
            log.debug("kaggle_loader.yielded", dataset=name, window_start=w_start)
