"""
Step 1: Dataset Schema Probe

Scans data/raw/external/ for all .csv / .xlsx / .xls / .parquet files and outputs:
  - File size, row count, encoding guess, separator guess
  - All column names + dtypes
  - Per-column non-null rate (sampled from first 5000 rows)
  - Per-column first 5 sample values
  - JD-text columns highlighted (object dtype, avg length > 100)
  - Large-file flag (> 500 MB) with recommended read strategy

Outputs:
  data/raw/external/SCHEMA_PROBE.md
  data/raw/external/schema_probe.json
"""

from __future__ import annotations

import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
EXTERNAL_DIR = PROJECT_ROOT / "data" / "raw" / "external"
PROBE_MD = EXTERNAL_DIR / "SCHEMA_PROBE.md"
PROBE_JSON = EXTERNAL_DIR / "schema_probe.json"
SIZE_THRESHOLD_MB = 500
SAMPLE_ROWS = 5000

# ---------------------------------------------------------------------------
# Encoding detection
# ---------------------------------------------------------------------------

def detect_encoding(path: Path, read_bytes: int = 65536) -> str:
    try:
        import chardet
        with open(path, "rb") as f:
            raw = f.read(read_bytes)
        result = chardet.detect(raw)
        enc = result.get("encoding") or "utf-8"
        return enc
    except ImportError:
        # chardet not installed yet — fall back to heuristic
        for enc in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
            try:
                with open(path, "r", encoding=enc, errors="strict") as f:
                    f.read(4096)
                return enc
            except (UnicodeDecodeError, LookupError):
                continue
        return "utf-8"


# ---------------------------------------------------------------------------
# Row counting (fast, no full load)
# ---------------------------------------------------------------------------

def count_rows_fast(path: Path) -> int:
    """Count lines via binary read (fast even for GB files)."""
    count = 0
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            count += chunk.count(b"\n")
    # subtract header line; add 1 if file doesn't end with newline
    return max(count - 1, 0)


def count_rows_polars(path: Path) -> int:
    """Use Polars lazy scan for large CSV/Parquet (avoids loading into memory)."""
    try:
        import polars as pl
        suffix = path.suffix.lower()
        if suffix == ".csv":
            lf = pl.scan_csv(path, encoding="utf8-lossy", ignore_errors=True)
        elif suffix == ".parquet":
            lf = pl.scan_parquet(path)
        else:
            return count_rows_fast(path)
        return lf.select(pl.len()).collect().item()
    except Exception:
        return count_rows_fast(path)


# ---------------------------------------------------------------------------
# Separator sniffing
# ---------------------------------------------------------------------------

def detect_sep(path: Path, encoding: str) -> str:
    try:
        with open(path, "r", encoding=encoding, errors="replace") as f:
            sample = f.read(4096)
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        return repr(dialect.delimiter)
    except Exception:
        return '","'


# ---------------------------------------------------------------------------
# Column-level stats from a small sample
# ---------------------------------------------------------------------------

def sample_column_stats(
    path: Path, encoding: str, sep: str, suffix: str
) -> list[dict]:
    """
    Return list of dicts, one per column:
      {name, dtype, non_null_rate, sample_values, avg_len, is_jd_text}
    Uses pandas for simplicity (only first SAMPLE_ROWS rows loaded).
    """
    import pandas as pd

    try:
        if suffix == ".csv":
            df = pd.read_csv(
                path,
                encoding=encoding,
                sep=sep.strip("'\""),
                nrows=SAMPLE_ROWS,
                on_bad_lines="skip",
                low_memory=False,
            )
        elif suffix in (".xlsx", ".xls"):
            df = pd.read_excel(path, nrows=SAMPLE_ROWS, engine="openpyxl")
        elif suffix == ".parquet":
            import pyarrow.parquet as pq
            pf = pq.ParquetFile(path)
            batch = next(pf.iter_batches(batch_size=SAMPLE_ROWS))
            df = batch.to_pandas()
        else:
            return []
    except Exception as e:
        return [{"error": str(e)}]

    stats = []
    for col in df.columns:
        series = df[col]
        non_null = series.notna().mean()
        dtype_str = str(series.dtype)
        samples = [
            str(v)[:100] for v in series.dropna().head(5).tolist()
        ]
        avg_len = 0.0
        if pd.api.types.is_string_dtype(series) or series.dtype == object:
            lengths = series.dropna().astype(str).str.len()
            avg_len = float(lengths.mean()) if len(lengths) > 0 else 0.0

        is_jd_text = avg_len > 100
        stats.append(
            {
                "name": str(col),
                "dtype": dtype_str,
                "non_null_rate": round(non_null, 3),
                "sample_values": samples,
                "avg_len": round(avg_len, 1),
                "is_jd_text": is_jd_text,
            }
        )
    return stats


# ---------------------------------------------------------------------------
# Main probe function
# ---------------------------------------------------------------------------

def probe_file(path: Path) -> dict:
    suffix = path.suffix.lower()
    size_bytes = path.stat().st_size
    size_mb = size_bytes / 1024 / 1024
    large_file = size_mb > SIZE_THRESHOLD_MB

    print(f"  Probing {path.name} ({size_mb:.1f} MB) ...", end="", flush=True)

    encoding = detect_encoding(path) if suffix != ".parquet" else "binary"
    sep = detect_sep(path, encoding) if suffix == ".csv" else "N/A"

    if large_file:
        row_count = count_rows_polars(path)
        read_strategy = (
            "polars_streaming_csv" if suffix == ".csv"
            else "polars_streaming_parquet" if suffix == ".parquet"
            else "xlsx_to_parquet_then_stream"
        )
    else:
        row_count = count_rows_fast(path) if suffix != ".parquet" else count_rows_polars(path)
        read_strategy = "pandas"

    col_stats = sample_column_stats(path, encoding, sep, suffix)

    print(f" {row_count:,} rows, {len(col_stats)} cols")

    return {
        "file": path.name,
        "path": str(path.relative_to(PROJECT_ROOT)),
        "size_mb": round(size_mb, 2),
        "row_count": row_count,
        "encoding": encoding,
        "separator": sep,
        "large_file": large_file,
        "read_strategy": read_strategy,
        "columns": col_stats,
        "probed_at": datetime.now().isoformat(),
    }


# ---------------------------------------------------------------------------
# Markdown report renderer
# ---------------------------------------------------------------------------

def render_markdown(results: list[dict]) -> str:
    lines = [
        "# Dataset Schema Probe Report",
        "",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Summary",
        "",
        "| File | Size (MB) | Rows | Encoding | Large File | Read Strategy |",
        "|------|-----------|------|----------|------------|---------------|",
    ]
    for r in results:
        lines.append(
            f"| `{r['file']}` "
            f"| {r['size_mb']} "
            f"| {r['row_count']:,} "
            f"| {r['encoding']} "
            f"| {'**YES**' if r['large_file'] else 'No'} "
            f"| `{r['read_strategy']}` |"
        )

    for r in results:
        lines += [
            "",
            f"---",
            "",
            f"## `{r['file']}`",
            "",
            f"- **Size**: {r['size_mb']} MB",
            f"- **Rows**: {r['row_count']:,}",
            f"- **Encoding**: `{r['encoding']}`",
            f"- **Separator**: `{r['separator']}`",
            f"- **Large file**: `{r['large_file']}`",
            f"- **Recommended strategy**: `{r['read_strategy']}`",
            "",
            "### Columns",
            "",
            "| # | Column | Dtype | Non-null% | Avg Len | JD Text? | Sample Values |",
            "|---|--------|-------|-----------|---------|----------|---------------|",
        ]

        for i, col in enumerate(r.get("columns", [])):
            if "error" in col:
                lines.append(f"| - | ERROR | {col['error']} | | | | |")
                continue
            samples = " / ".join(col["sample_values"][:3])[:80]
            jd_flag = "**YES**" if col["is_jd_text"] else ""
            lines.append(
                f"| {i} "
                f"| `{col['name']}` "
                f"| {col['dtype']} "
                f"| {col['non_null_rate']*100:.0f}% "
                f"| {col['avg_len']} "
                f"| {jd_flag} "
                f"| {samples} |"
            )

        # Highlight JD text candidates
        jd_cols = [c["name"] for c in r.get("columns", []) if c.get("is_jd_text")]
        if jd_cols:
            lines += [
                "",
                f"> **JD Text Candidates** (dtype=object, avg_len > 100): "
                + ", ".join(f"`{c}`" for c in jd_cols),
            ]

    lines += [
        "",
        "---",
        "",
        "## Next Steps",
        "",
        "1. Review column mappings above",
        "2. Confirm `configs/field_mapping.yaml` is correct",
        "3. Run `uv run kb-build ingest --all`",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    print(f"\nScanning {EXTERNAL_DIR} ...")
    print(f"Threshold for large file: {SIZE_THRESHOLD_MB} MB\n")

    extensions = {".csv", ".xlsx", ".xls", ".parquet"}
    files = sorted(
        [p for p in EXTERNAL_DIR.iterdir() if p.suffix.lower() in extensions],
        key=lambda p: p.name,
    )

    if not files:
        print(f"[WARN] No .csv/.xlsx/.xls/.parquet files found in {EXTERNAL_DIR}")
        sys.exit(0)

    results = []
    for path in files:
        result = probe_file(path)
        results.append(result)

    # Write JSON
    PROBE_JSON.write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\n[OK] JSON summary: {PROBE_JSON}")

    # Write Markdown
    md = render_markdown(results)
    PROBE_MD.write_text(md, encoding="utf-8")
    print(f"[OK] Markdown report: {PROBE_MD}")

    # Print large file summary
    large = [r for r in results if r["large_file"]]
    print(f"\nLarge files (> {SIZE_THRESHOLD_MB} MB): {len(large)}")
    for r in large:
        print(f"  - {r['file']} ({r['size_mb']} MB) → strategy: {r['read_strategy']}")

    print()
    print("=" * 70)
    print(
        "[PROBE DONE] 请检查 SCHEMA_PROBE.md，确认字段映射草案 "
        "configs/field_mapping.yaml 无误后，运行步骤 3"
    )
    print("=" * 70)


if __name__ == "__main__":
    main()
