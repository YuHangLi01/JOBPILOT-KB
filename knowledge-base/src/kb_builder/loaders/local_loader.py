"""
Local dataset loader.

Reads field_mapping.yaml, iterates each configured dataset, and yields
validated RawJD records.  Uses Polars streaming for large files and pandas
(or openpyxl) for smaller ones.

Rejection log is written to data/raw/external/_rejected/<source>_rejected.jsonl
so problem rows can be reviewed without blocking the pipeline.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterator

import structlog
import yaml

from kb_builder.schema import RawJD

log = structlog.get_logger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent  # knowledge-base/
DEFAULT_CONFIG = PROJECT_ROOT / "configs" / "field_mapping.yaml"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def load_all(
    config_path: Path = DEFAULT_CONFIG,
    *,
    sources: list[str] | None = None,
) -> Iterator[RawJD]:
    """
    Yield RawJD records from all (or a subset of) configured datasets.

    Args:
        config_path: Path to field_mapping.yaml.
        sources: If given, only load datasets with matching source_tag values.
    """
    cfg = _load_config(config_path)
    stream_cfg = cfg.get("streaming", {})
    size_threshold = stream_cfg.get("size_threshold_mb", 500)
    chunk_rows = stream_cfg.get("chunk_rows", 50_000)
    prefilter_len = stream_cfg.get("prefilter_desc_min_length", 50)
    max_per_source = stream_cfg.get("max_sample_per_source", 50_000)

    for ds_name, ds_cfg in cfg.get("datasets", {}).items():
        source_tag: str = ds_cfg["source_tag"]
        if sources and source_tag not in sources:
            continue

        file_path = PROJECT_ROOT / ds_cfg["file"]
        if not file_path.exists():
            log.warning("dataset_file_missing", file=str(file_path))
            continue

        log.info("loading_dataset", source=source_tag, file=file_path.name)
        yield from _load_dataset(
            file_path=file_path,
            ds_cfg=ds_cfg,
            size_threshold_mb=size_threshold,
            chunk_rows=chunk_rows,
            prefilter_desc_min_length=prefilter_len,
            max_sample=max_per_source,
        )


def load_source(
    source_tag: str,
    config_path: Path = DEFAULT_CONFIG,
) -> Iterator[RawJD]:
    """Convenience wrapper to load a single source by its source_tag."""
    yield from load_all(config_path, sources=[source_tag])


# ---------------------------------------------------------------------------
# Per-dataset loader
# ---------------------------------------------------------------------------


def _load_dataset(
    file_path: Path,
    ds_cfg: dict[str, Any],
    *,
    size_threshold_mb: int,
    chunk_rows: int,
    prefilter_desc_min_length: int,
    max_sample: int,
) -> Iterator[RawJD]:
    source_tag: str = ds_cfg["source_tag"]
    col_mapping: dict[str, list[str]] = ds_cfg["columns"]
    is_large: bool = ds_cfg.get("large_file", False)

    size_mb = file_path.stat().st_size / 1024 / 1024
    use_streaming = is_large or size_mb > size_threshold_mb

    # Prepare rejection log directory
    rejected_dir = file_path.parent / "_rejected"
    rejected_dir.mkdir(exist_ok=True)
    rejected_path = rejected_dir / f"{source_tag}_rejected.jsonl"

    # Lazy import to avoid hard dependency at module level
    from kb_builder.cleaners.category_classifier import classify  # noqa: PLC0415

    # File mtime as a stable crawled_at proxy
    crawled_at = datetime.fromtimestamp(file_path.stat().st_mtime, tz=UTC)

    yielded = 0
    rejected = 0

    row_iter = _iter_rows(
        file_path=file_path,
        col_mapping=col_mapping,
        use_streaming=use_streaming,
        chunk_rows=chunk_rows,
        prefilter_desc_min_length=prefilter_desc_min_length,
        max_rows=max_sample,
    )

    with open(rejected_path, "w", encoding="utf-8") as rej_fh:
        for row_idx, row in enumerate(row_iter):
            company = _str(row.get("company"))
            job_title = _str(row.get("job_title"))
            description = _str(row.get("description"))
            requirements = _str(row.get("requirements"))
            location = _str(row.get("location"))
            publish_date = _str(row.get("publish_date"))
            category_hint = _str(row.get("category_hint"))

            if not company or not job_title or not description:
                _write_rejected(rej_fh, source_tag, row_idx, row, "missing_required_field")
                rejected += 1
                continue

            # Merge description + requirements
            if requirements:
                full_desc = description + "\n\n任职要求：\n" + requirements
            else:
                full_desc = description

            # Generate deterministic ID
            jd_id = hashlib.sha256(
                f"{source_tag}|{company}|{job_title}|{row_idx}".encode()
            ).hexdigest()[:12]

            # Classify category
            category = classify(job_title, category_hint)

            try:
                raw = RawJD(
                    jd_id=jd_id,
                    source=source_tag,  # type: ignore[arg-type]
                    source_url=None,
                    crawled_at=crawled_at,
                    company=company,
                    job_title=job_title,
                    location=location,
                    publish_date=publish_date,
                    description=full_desc,
                )
                # Attach category as a private attribute for downstream use
                raw.__dict__["_category"] = category
                yield raw
                yielded += 1
            except Exception as exc:
                _write_rejected(rej_fh, source_tag, row_idx, row, str(exc))
                rejected += 1

    log.info(
        "dataset_loaded",
        source=source_tag,
        yielded=yielded,
        rejected=rejected,
    )


# ---------------------------------------------------------------------------
# Row iteration (routing between pandas and streaming)
# ---------------------------------------------------------------------------


def _iter_rows(
    file_path: Path,
    col_mapping: dict[str, list[str]],
    *,
    use_streaming: bool,
    chunk_rows: int,
    prefilter_desc_min_length: int,
    max_rows: int,
) -> Iterator[dict[str, Any]]:
    suffix = file_path.suffix.lower()

    if use_streaming or suffix == ".csv":
        from kb_builder.loaders.streaming import stream_rows  # noqa: PLC0415
        yield from stream_rows(
            file_path,
            col_mapping,
            chunk_rows=chunk_rows,
            prefilter_desc_min_length=prefilter_desc_min_length,
            max_rows=max_rows,
        )
    elif suffix in (".xlsx", ".xls"):
        # openpyxl path (always for xlsx regardless of size)
        from kb_builder.loaders.streaming import stream_rows  # noqa: PLC0415
        yield from stream_rows(
            file_path,
            col_mapping,
            chunk_rows=chunk_rows,
            prefilter_desc_min_length=prefilter_desc_min_length,
            max_rows=max_rows,
        )
    else:
        # Pandas fallback for small CSV / parquet
        yield from _iter_pandas(file_path, col_mapping, max_rows=max_rows)


def _iter_pandas(
    file_path: Path,
    col_mapping: dict[str, list[str]],
    *,
    max_rows: int,
) -> Iterator[dict[str, Any]]:
    import pandas as pd  # noqa: PLC0415

    suffix = file_path.suffix.lower()
    try:
        if suffix == ".csv":
            df = pd.read_csv(
                file_path,
                encoding="utf-8-sig",
                nrows=max_rows,
                on_bad_lines="skip",
                low_memory=False,
            )
        elif suffix == ".parquet":
            df = pd.read_parquet(file_path)
            if max_rows:
                df = df.head(max_rows)
        else:
            return
    except Exception as e:
        log.error("pandas_read_error", file=str(file_path), error=str(e))
        return

    # Rename columns to target names
    rename = {}
    for target, candidates in col_mapping.items():
        for cand in candidates:
            if cand in df.columns:
                rename[cand] = target
                break

    df = df.rename(columns=rename)

    for _, row in df.iterrows():
        yield {k: (None if _is_na(v) else v) for k, v in row.items()}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _load_config(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _str(val: Any) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    return s if s and s.lower() not in ("nan", "none", "null", "") else None


def _is_na(val: Any) -> bool:
    try:
        import math
        return val is None or (isinstance(val, float) and math.isnan(val))
    except Exception:
        return val is None


def _write_rejected(
    fh: Any,
    source: str,
    row_idx: int,
    row: dict,
    reason: str,
) -> None:
    entry = {
        "source": source,
        "row_idx": row_idx,
        "reason": reason,
        "data": {k: str(v)[:200] for k, v in row.items() if v is not None},
    }
    fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
