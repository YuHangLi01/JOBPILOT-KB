"""
kb-build CLI -- JD Dataset Builder entry point.

Commands:
  crawl   -- [DEPRECATED alias for ingest] Crawl from Boss, Lagou, or Kaggle CSV
  ingest  -- Load local dataset files and produce raw JSONL
  probe   -- Inspect local dataset files and produce SCHEMA_PROBE.md
  prepare -- Pre-convert large XLSX files to Parquet for streaming
  clean   -- Clean raw JSONL files -> data/clean/jd_clean_full.jsonl
  sample  -- Stratified sample from jd_clean_full.jsonl -> jd_clean.jsonl
  analyze -- Produce distribution report and chart
"""

import sys
from enum import Enum
from pathlib import Path
from typing import Iterator, Optional

import structlog
import typer
from tqdm import tqdm

app = typer.Typer(
    name="kb-build",
    help="JobPilot knowledge-base: JD dataset builder",
    no_args_is_help=True,
)

structlog.configure(
    processors=[
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="%H:%M:%S"),
        structlog.dev.ConsoleRenderer(),
    ]
)

logger = structlog.get_logger(__name__)


class Source(str, Enum):
    boss = "boss"
    lagou = "lagou"
    kaggle = "kaggle"


# -----------------------------------------------------------------------
# crawl
# -----------------------------------------------------------------------

@app.command()
def crawl(
    source: Source = typer.Option(..., help="Data source: boss | lagou | kaggle"),
    max_items: int = typer.Option(750, help="Max raw items to collect"),
    output: Path = typer.Option(
        Path("data/raw/crawled.jsonl"), help="Output JSONL path"
    ),
    kaggle_path: Optional[Path] = typer.Option(
        None,
        "--path",
        help="Path to local Kaggle CSV (required when --source kaggle)",
    ),
    headless: bool = typer.Option(True, help="Run browser in headless mode"),
) -> None:
    """
    Crawl JD data from the specified source.

    For Boss/Lagou: Uses Playwright (headless Chromium).
    For Kaggle: Loads a pre-downloaded CSV file.

    If anti-crawl is detected 3 times, the command exits with code 2
    so run_full_pipeline.sh can automatically switch to Kaggle fallback.
    """
    output.parent.mkdir(parents=True, exist_ok=True)

    if source == Source.boss:
        _crawl_boss(max_items, output, headless)
    elif source == Source.lagou:
        _crawl_lagou(max_items, output, headless)
    elif source == Source.kaggle:
        if not kaggle_path:
            typer.echo("ERROR: --path is required when --source kaggle", err=True)
            raise typer.Exit(1)
        _crawl_kaggle(kaggle_path, max_items, output)


def _crawl_boss(max_items: int, output: Path, headless: bool) -> None:
    from kb_builder.crawlers.base import AntiCrawlDetected
    from kb_builder.crawlers.boss_crawler import BossCrawler

    crawler = BossCrawler(checkpoint_path=output, headless=headless)
    try:
        items = list(
            tqdm(crawler.crawl(max_items), total=max_items, desc="Boss", unit="jd")
        )
        typer.echo(f"[OK] Boss crawl done: {len(items)} items -> {output}")
    except AntiCrawlDetected as exc:
        typer.echo(f"[WARN] Anti-crawl detected: {exc}", err=True)
        typer.echo("Tip: switch to Kaggle fallback with --source kaggle", err=True)
        raise typer.Exit(2)
    except Exception as exc:
        typer.echo(f"[FAIL] Boss crawl failed: {exc}", err=True)
        raise typer.Exit(2)


def _crawl_lagou(max_items: int, output: Path, headless: bool) -> None:
    from kb_builder.crawlers.base import AntiCrawlDetected
    from kb_builder.crawlers.lagou_crawler import LagouCrawler

    crawler = LagouCrawler(checkpoint_path=output, headless=headless)
    try:
        items = list(
            tqdm(crawler.crawl(max_items), total=max_items, desc="Lagou", unit="jd")
        )
        typer.echo(f"[OK] Lagou crawl done: {len(items)} items -> {output}")
    except AntiCrawlDetected as exc:
        typer.echo(f"[WARN] Anti-crawl detected: {exc}", err=True)
        raise typer.Exit(2)
    except Exception as exc:
        typer.echo(f"[FAIL] Lagou crawl failed: {exc}", err=True)
        raise typer.Exit(2)


def _crawl_kaggle(csv_path: Path, max_items: int, output: Path) -> None:
    from kb_builder.crawlers.kaggle_loader import KaggleLoader

    loader = KaggleLoader(checkpoint_path=output)
    items = []
    try:
        for item in tqdm(
            loader.load_from_csv(str(csv_path), max_items=max_items),
            desc="Kaggle CSV",
            unit="jd",
        ):
            items.append(item)
    except FileNotFoundError as exc:
        typer.echo(f"[FAIL] CSV not found: {exc}", err=True)
        raise typer.Exit(1)

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as f:
        for item in items:
            f.write(item.model_dump_json(exclude={"raw_html"}) + "\n")
    typer.echo(f"[OK] Kaggle load done: {len(items)} items -> {output}")


# -----------------------------------------------------------------------
# Helpers for capped raw iteration
# -----------------------------------------------------------------------

def _capped_raw_iter(it: Iterator, cap: int) -> Iterator:
    """Yield at most *cap* records from *it*."""
    from itertools import islice  # noqa: PLC0415
    yield from islice(it, cap)


def _capped_raw_dir(dir_path: Path, cap_per_source: int) -> "Iterator[RawJD]":
    """Load all JSONL files from *dir_path*, capping each file at *cap_per_source* records."""
    from kb_builder.cleaners.jd_cleaner import JDCleaner  # noqa: PLC0415
    for p in sorted(dir_path.glob("*.jsonl")):
        logger.info("load_raw.file", path=str(p), cap=cap_per_source)
        yield from _capped_raw_iter(JDCleaner.load_raw_jsonl(p), cap_per_source)


# -----------------------------------------------------------------------
# clean
# -----------------------------------------------------------------------

@app.command()
def clean(
    input_dir: Path = typer.Option(
        Path("data/raw"), "--input", help="Input directory or JSONL file"
    ),
    output: Path = typer.Option(
        Path("data/clean/jd_clean.jsonl"), help="Output JSONL path"
    ),
    target_count: int = typer.Option(500, help="Target minimum record count"),
    min_len: int = typer.Option(200, help="Minimum JD text length"),
    max_len: int = typer.Option(2000, help="Maximum JD text length"),
    max_per_source: int = typer.Option(
        5000,
        help="Max records to read per source JSONL before cleaning (speed guard for large ingest)",
    ),
    simhash_threshold: int = typer.Option(
        3,
        help="SimHash Hamming distance threshold for near-dedup (0=off, higher=more permissive)",
    ),
) -> None:
    """
    Clean raw JSONL files and produce a deduplicated, validated dataset.

    Reads all *.jsonl files from --input directory (or a single file).
    Applies HTML stripping, PII removal, length filtering, and deduplication.
    Validates each record against the CleanJD Pydantic schema.
    """
    from kb_builder.cleaners.jd_cleaner import JDCleaner

    cleaner = JDCleaner(min_len=min_len, max_len=max_len, simhash_threshold=simhash_threshold)

    if input_dir.is_file():
        raw_iter = _capped_raw_iter(JDCleaner.load_raw_jsonl(input_dir), max_per_source)
    elif input_dir.is_dir():
        raw_iter = _capped_raw_dir(input_dir, max_per_source)
    else:
        typer.echo(f"[FAIL] Input path not found: {input_dir}", err=True)
        raise typer.Exit(1)

    clean_items = list(
        tqdm(cleaner.clean(raw_iter), desc="Cleaning", unit="jd")
    )

    typer.echo("\nCleaning stats:")
    for k, v in cleaner.stats.items():
        typer.echo(f"  {k}: {v}")

    if len(clean_items) < target_count:
        typer.echo(
            f"\n[WARN] Only {len(clean_items)} clean records (target: {target_count})."
            "\n  Consider adding more raw data sources.",
            err=True,
        )
    else:
        typer.echo(f"\n[OK] {len(clean_items)} clean records (target met: >={target_count})")

    JDCleaner.write_jsonl(clean_items, output)
    typer.echo(f"[OK] Written to {output}")


# -----------------------------------------------------------------------
# analyze
# -----------------------------------------------------------------------

@app.command()
def analyze(
    input_file: Path = typer.Option(
        Path("data/clean/jd_clean.jsonl"),
        "--input",
        help="Path to jd_clean.jsonl",
    ),
    output_dir: Optional[Path] = typer.Option(
        None, help="Output directory for report + chart (defaults to input dir)"
    ),
) -> None:
    """
    Analyze the cleaned JD dataset and generate a distribution report.

    Produces:
      - data/clean/jd_distribution_report.md
      - data/clean/jd_distribution.png
    """
    from kb_builder.quality.jd_analyzer import run_analysis

    if not input_file.exists():
        typer.echo(f"[FAIL] Input file not found: {input_file}", err=True)
        raise typer.Exit(1)

    stats = run_analysis(input_file, output_dir)

    if not stats:
        typer.echo("[FAIL] No records found -- check the input file.", err=True)
        raise typer.Exit(1)

    typer.echo("\n=== Analysis Complete ===")
    typer.echo(f"Total records : {stats['total']}")
    typer.echo(f"Sources       : {', '.join(stats['sources'])}")
    typer.echo(f"Avg length    : {stats['overall_avg_length']} chars")
    typer.echo("\nPer-source breakdown:")
    for src, info in stats["per_source"].items():
        typer.echo(
            f"  {src:12s}  count={info['count']:4d}  "
            f"avg={info['avg_length']:6.0f}  "
            f"langs={info['language_dist']}"
        )

    out = output_dir or input_file.parent
    typer.echo(f"\n[OK] Report: {out / 'jd_distribution_report.md'}")
    typer.echo(f"[OK] Chart : {out / 'jd_distribution.png'}")


# -----------------------------------------------------------------------
# probe
# -----------------------------------------------------------------------

@app.command()
def probe(
    input_dir: Path = typer.Option(
        Path("data/raw/external"),
        "--input-dir",
        help="Directory containing raw dataset files",
    ),
    output: Optional[Path] = typer.Option(
        None,
        help="Output path for SCHEMA_PROBE.md (defaults to <input-dir>/SCHEMA_PROBE.md)",
    ),
) -> None:
    """
    Inspect local dataset files and produce SCHEMA_PROBE.md + schema_probe.json.

    Scans --input-dir for .csv / .xlsx / .xls / .parquet files, reports
    column names, dtypes, non-null rates, and sample values.
    """
    import subprocess

    scripts_dir = Path(__file__).parent.parent.parent.parent / "scripts"
    script = scripts_dir / "inspect_datasets.py"
    if not script.exists():
        typer.echo(f"[FAIL] Probe script not found: {script}", err=True)
        raise typer.Exit(1)

    typer.echo(f"[INFO] Running dataset probe on {input_dir} ...")
    result = subprocess.run(
        [sys.executable, str(script)],
        capture_output=False,
    )
    raise typer.Exit(result.returncode)


# -----------------------------------------------------------------------
# prepare
# -----------------------------------------------------------------------

@app.command()
def prepare(
    source: str = typer.Option(
        "all",
        help="Dataset source tag (e.g. zhilian_2025) or 'all'",
    ),
    config: Path = typer.Option(
        Path("configs/field_mapping.yaml"),
        help="Path to field_mapping.yaml",
    ),
) -> None:
    """
    Pre-convert large XLSX files to Parquet for streaming efficiency.

    Only files flagged as large_file=true or > 500 MB are converted.
    Already-converted files are skipped (mtime check).
    """
    import yaml  # noqa: PLC0415

    from kb_builder.loaders.streaming import ensure_parquet_for_large_xlsx  # noqa: PLC0415

    project_root = Path(__file__).parent.parent.parent
    cfg_path = project_root / config if not config.is_absolute() else config

    if not cfg_path.exists():
        typer.echo(f"[FAIL] Config not found: {cfg_path}", err=True)
        raise typer.Exit(1)

    with open(cfg_path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    threshold = cfg.get("streaming", {}).get("size_threshold_mb", 500)
    converted = 0

    for ds_name, ds_cfg in cfg.get("datasets", {}).items():
        tag = ds_cfg.get("source_tag", ds_name)
        if source != "all" and tag != source:
            continue

        file_path = project_root / ds_cfg["file"]
        if not file_path.exists():
            typer.echo(f"[WARN] File not found: {file_path}")
            continue

        if file_path.suffix.lower() in (".xlsx", ".xls"):
            result = ensure_parquet_for_large_xlsx(file_path, size_threshold_mb=threshold)
            if result != file_path:
                typer.echo(f"[OK] Converted {file_path.name} -> {result.name}")
                converted += 1
            else:
                typer.echo(f"[SKIP] {file_path.name} is under threshold ({threshold} MB)")

    typer.echo(f"\n[OK] Prepare done. Converted: {converted} file(s).")


# -----------------------------------------------------------------------
# ingest
# -----------------------------------------------------------------------

@app.command()
def ingest(
    source: str = typer.Option(
        "all",
        help="Source tag (zhilian_2025 | zhilian_2024 | itjobs | all)",
    ),
    config: Path = typer.Option(
        Path("configs/field_mapping.yaml"),
        help="Path to field_mapping.yaml",
    ),
    output_dir: Path = typer.Option(
        Path("data/raw"),
        help="Output directory for per-source JSONL files",
    ),
) -> None:
    """
    Load local dataset files and write raw JSONL records.

    Reads from configs/field_mapping.yaml, streams each dataset, applies
    category classification, and writes one JSONL per source to --output-dir.
    Records that fail Pydantic validation are logged to data/raw/external/_rejected/.
    """
    from kb_builder.loaders.local_loader import load_all  # noqa: PLC0415

    project_root = Path(__file__).parent.parent.parent
    cfg_path = project_root / config if not config.is_absolute() else config
    out_dir = project_root / output_dir if not output_dir.is_absolute() else output_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    sources_filter = None if source == "all" else [source]

    # Collect per-source
    from collections import defaultdict  # noqa: PLC0415

    buckets: dict[str, list] = defaultdict(list)
    total = 0
    for raw in tqdm(
        load_all(cfg_path, sources=sources_filter),
        desc="Ingesting",
        unit="jd",
    ):
        buckets[raw.source].append(raw)
        total += 1

    # Write per-source JSONL
    for src_tag, records in buckets.items():
        out_path = out_dir / f"{src_tag}.jsonl"
        with open(out_path, "w", encoding="utf-8") as f:
            for r in records:
                f.write(r.model_dump_json(exclude={"raw_html"}) + "\n")
        typer.echo(f"[OK] {src_tag}: {len(records):,} records -> {out_path}")

    typer.echo(f"\n[OK] Ingest complete. Total records: {total:,}")


# -----------------------------------------------------------------------
# sample
# -----------------------------------------------------------------------

@app.command()
def sample(
    input_file: Path = typer.Option(
        Path("data/clean/jd_clean_full.jsonl"),
        "--input",
        help="Full cleaned JSONL (output of 'clean')",
    ),
    output: Path = typer.Option(
        Path("data/clean/jd_clean.jsonl"),
        help="Output JSONL (exactly 500 stratified records)",
    ),
    config: Path = typer.Option(
        Path("configs/field_mapping.yaml"),
        help="Path to field_mapping.yaml (for sampling parameters)",
    ),
) -> None:
    """
    Stratified sample 500 records from the full cleaned dataset.

    Guarantees:
      - 80-120 records per category (tech/product/design/ops/mgmt)
      - >= 50 records per source
      - Total exactly 500 (or between 500-600 if distribution is tight)
    """
    from kb_builder.quality.stratified_sampler import run_sampling  # noqa: PLC0415

    project_root = Path(__file__).parent.parent.parent
    cfg_path = project_root / config if not config.is_absolute() else config

    if not input_file.is_absolute():
        input_file = project_root / input_file
    if not output.is_absolute():
        output = project_root / output

    if not input_file.exists():
        typer.echo(f"[FAIL] Input file not found: {input_file}", err=True)
        raise typer.Exit(1)

    report = run_sampling(input_file, output, cfg_path)

    typer.echo("\n=== Sampling Report ===")
    typer.echo(f"Input records  : {report['input_count']}")
    typer.echo(f"Output records : {report['output_count']}")
    typer.echo(f"Per-category   : {report['per_category']}")
    typer.echo(f"Per-source     : {report['per_source']}")
    if report.get("underfilled_categories"):
        typer.echo(
            f"[WARN] Underfilled categories: {report['underfilled_categories']}",
            err=True,
        )
    typer.echo(f"\n[OK] Written to {output}")


if __name__ == "__main__":
    app()
