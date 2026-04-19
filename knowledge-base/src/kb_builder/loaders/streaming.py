"""
Large-file streaming utilities.

Design principles:
1. Files > streaming.size_threshold_mb use Polars lazy + streaming engine
2. CSV  → pl.scan_csv, column pruning, pre-filter, collect(engine="streaming")
3. Parquet → pl.scan_parquet, same pipeline
4. XLSX → openpyxl read_only + iter_rows  (no Polars xlsx support)
5. All paths yield unified dict generators; callers have no awareness of strategy
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterator, Mapping

import polars as pl
import structlog

log = structlog.get_logger(__name__)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def stream_rows(
    file_path: Path,
    column_mapping: Mapping[str, list[str]],
    *,
    chunk_rows: int = 50_000,
    prefilter_desc_min_length: int = 50,
    max_rows: int | None = None,
) -> Iterator[dict[str, Any]]:
    """
    Route to the correct streaming reader based on file extension.

    Each yielded dict has keys normalised to the *target* field names from
    ``column_mapping`` (e.g. ``"company"``, ``"job_title"``).

    Args:
        file_path: Path to the source file.
        column_mapping: ``{target: [candidate_col_names]}`` mapping.
        chunk_rows: Rows per slice when iterating a collected DataFrame.
        prefilter_desc_min_length: Drop rows where ``description`` is shorter.
        max_rows: Hard cap on rows yielded (applied before collect).
    """
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        yield from _stream_csv_polars(
            file_path, column_mapping,
            chunk_rows=chunk_rows,
            prefilter_desc_min_length=prefilter_desc_min_length,
            max_rows=max_rows,
        )
    elif suffix == ".parquet":
        yield from _stream_parquet_polars(
            file_path, column_mapping,
            chunk_rows=chunk_rows,
            prefilter_desc_min_length=prefilter_desc_min_length,
            max_rows=max_rows,
        )
    elif suffix in (".xlsx", ".xls"):
        yield from _stream_xlsx_openpyxl(
            file_path, column_mapping,
            prefilter_desc_min_length=prefilter_desc_min_length,
            max_rows=max_rows,
        )
    else:
        raise ValueError(f"Unsupported file type: {suffix}")


# ---------------------------------------------------------------------------
# CSV via Polars lazy streaming
# ---------------------------------------------------------------------------


def _stream_csv_polars(
    file_path: Path,
    column_mapping: Mapping[str, list[str]],
    *,
    chunk_rows: int,
    prefilter_desc_min_length: int,
    max_rows: int | None,
) -> Iterator[dict[str, Any]]:
    """
    scan_csv → select only needed cols → rename → filter → limit → collect.

    Memory estimate: 50k rows × 400 B/row ≈ 20 MB per chunk, safe on 8 GB RAM.
    """
    actual_cols = pl.scan_csv(
        file_path, n_rows=0,
        encoding="utf8-lossy",
        ignore_errors=True,
    ).collect_schema().names()
    rename_map, select_cols = _build_rename_map(actual_cols, column_mapping)

    if not select_cols:
        log.warning("csv_no_matching_cols", file=str(file_path))
        return

    lf = (
        pl.scan_csv(
            file_path,
            encoding="utf8-lossy",
            ignore_errors=True,
            try_parse_dates=False,
            low_memory=True,
            rechunk=False,
        )
        .select(select_cols)
        .rename(rename_map)
    )

    if "description" in rename_map.values():
        lf = lf.filter(
            pl.col("description").is_not_null()
            & (pl.col("description").str.len_chars() >= prefilter_desc_min_length)
        )

    if max_rows is not None:
        lf = lf.limit(max_rows)

    df = _collect_streaming(lf)
    log.info("csv_loaded", file=file_path.name, rows=df.height)

    for sub in df.iter_slices(n_rows=chunk_rows):
        for row in sub.iter_rows(named=True):
            yield dict(row)


# ---------------------------------------------------------------------------
# Parquet via Polars lazy streaming
# ---------------------------------------------------------------------------


def _stream_parquet_polars(
    file_path: Path,
    column_mapping: Mapping[str, list[str]],
    *,
    chunk_rows: int,
    prefilter_desc_min_length: int,
    max_rows: int | None,
) -> Iterator[dict[str, Any]]:
    actual_cols = pl.scan_parquet(file_path).collect_schema().names()
    rename_map, select_cols = _build_rename_map(actual_cols, column_mapping)

    if not select_cols:
        log.warning("parquet_no_matching_cols", file=str(file_path))
        return

    lf = (
        pl.scan_parquet(file_path, low_memory=True, rechunk=False)
        .select(select_cols)
        .rename(rename_map)
    )

    if "description" in rename_map.values():
        lf = lf.filter(
            pl.col("description").is_not_null()
            & (pl.col("description").str.len_chars() >= prefilter_desc_min_length)
        )

    if max_rows is not None:
        lf = lf.limit(max_rows)

    df = _collect_streaming(lf)
    log.info("parquet_loaded", file=file_path.name, rows=df.height)

    for sub in df.iter_slices(n_rows=chunk_rows):
        for row in sub.iter_rows(named=True):
            yield dict(row)


# ---------------------------------------------------------------------------
# XLSX via openpyxl read_only
# ---------------------------------------------------------------------------


def _stream_xlsx_openpyxl(
    file_path: Path,
    column_mapping: Mapping[str, list[str]],
    *,
    prefilter_desc_min_length: int,
    max_rows: int | None,
) -> Iterator[dict[str, Any]]:
    """
    openpyxl read_only + iter_rows is the only memory-safe path for xlsx.
    For files > 500 MB, prefer converting to parquet first via
    ``ensure_parquet_for_large_xlsx()``.
    """
    from openpyxl import load_workbook  # noqa: PLC0415

    wb = load_workbook(file_path, read_only=True, data_only=True)
    ws = wb.active
    if ws is None:
        log.warning("xlsx_no_active_sheet", file=str(file_path))
        wb.close()
        return

    rows_iter = ws.iter_rows(values_only=True)
    try:
        raw_header = next(rows_iter)
    except StopIteration:
        wb.close()
        return

    header = [str(c).strip() if c is not None else "" for c in raw_header]

    # Build index → target mapping
    rename_idx: dict[int, str] = {}
    for target, candidates in column_mapping.items():
        for idx, col_name in enumerate(header):
            if col_name in candidates:
                rename_idx[idx] = target
                break

    if "company" not in rename_idx.values() and "job_title" not in rename_idx.values():
        log.error(
            "xlsx_missing_required_cols",
            file=str(file_path),
            header=header[:10],
        )
        wb.close()
        return

    count = 0
    for raw_row in rows_iter:
        record: dict[str, Any] = {}
        for idx, target in rename_idx.items():
            record[target] = raw_row[idx] if idx < len(raw_row) else None

        desc = record.get("description")
        if not desc or len(str(desc)) < prefilter_desc_min_length:
            continue

        yield record
        count += 1
        if max_rows is not None and count >= max_rows:
            break

    wb.close()
    log.info("xlsx_loaded", file=file_path.name, rows=count)


# ---------------------------------------------------------------------------
# Large XLSX → Parquet conversion (offline pre-processing)
# ---------------------------------------------------------------------------


def ensure_parquet_for_large_xlsx(
    file_path: Path,
    size_threshold_mb: int = 500,
) -> Path:
    """
    If ``file_path`` is an xlsx larger than ``size_threshold_mb``, convert it
    to parquet (streaming) and return the parquet path.  Subsequent calls
    re-use the cached parquet if it is newer than the source xlsx.
    """
    size_mb = file_path.stat().st_size / 1024 / 1024
    if size_mb <= size_threshold_mb:
        return file_path

    cache = file_path.with_suffix(".parquet")
    if cache.exists() and cache.stat().st_mtime >= file_path.stat().st_mtime:
        log.info("parquet_cache_hit", path=str(cache))
        return cache

    log.warning(
        "converting_large_xlsx",
        path=str(file_path),
        size_mb=round(size_mb, 1),
        target=str(cache),
    )
    _convert_xlsx_to_parquet(file_path, cache)
    return cache


def _convert_xlsx_to_parquet(src: Path, dst: Path) -> None:
    """openpyxl read_only → pyarrow batched write."""
    from typing import Any as _Any  # noqa: PLC0415

    import pyarrow as pa  # noqa: PLC0415
    import pyarrow.parquet as pq  # noqa: PLC0415
    from openpyxl import load_workbook  # noqa: PLC0415

    wb = load_workbook(src, read_only=True, data_only=True)
    ws = wb.active
    if ws is None:
        raise ValueError(f"No active sheet in {src}")

    rows = ws.iter_rows(values_only=True)
    raw_header = next(rows)
    header = [str(c) if c is not None else f"col_{i}" for i, c in enumerate(raw_header)]

    BATCH = 50_000
    writer: pq.ParquetWriter | None = None
    buf: list[tuple[_Any, ...]] = []

    def _flush() -> None:
        nonlocal writer, buf
        if not buf:
            return
        arrays = [
            pa.array([row[i] if i < len(row) else None for row in buf])
            for i in range(len(header))
        ]
        table = pa.table(dict(zip(header, arrays)))
        if writer is None:
            writer = pq.ParquetWriter(dst, table.schema, compression="snappy")
        writer.write_table(table)
        buf = []

    try:
        for row in rows:
            buf.append(row)
            if len(buf) >= BATCH:
                _flush()
        _flush()
    finally:
        if writer is not None:
            writer.close()
        wb.close()

    log.info("xlsx_converted_to_parquet", src=str(src), dst=str(dst))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _collect_streaming(lf: pl.LazyFrame) -> pl.DataFrame:
    """Collect a LazyFrame using the streaming engine (with fallback)."""
    try:
        return lf.collect(engine="streaming")
    except (TypeError, pl.exceptions.InvalidOperationError):
        try:
            return lf.collect(streaming=True)  # type: ignore[call-arg]
        except TypeError:
            return lf.collect()


def _build_rename_map(
    source_cols: list[str],
    column_mapping: Mapping[str, list[str]],
) -> tuple[dict[str, str], list[str]]:
    """
    Match ``source_cols`` against ``column_mapping`` candidates.

    Returns ``(rename_map, select_cols)`` where rename_map maps
    actual→target and select_cols is the subset to pass to ``.select()``.
    """
    rename_map: dict[str, str] = {}
    select_cols: list[str] = []
    for target, candidates in column_mapping.items():
        for cand in candidates:
            if cand in source_cols:
                if cand not in rename_map:  # avoid duplicate select
                    rename_map[cand] = target
                    select_cols.append(cand)
                break
    return rename_map, select_cols
