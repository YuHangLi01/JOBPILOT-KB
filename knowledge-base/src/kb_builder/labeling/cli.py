"""
kb-label CLI — LLM annotation pipeline for JD labeling.

Commands:
  llm-annotate         Run LLM annotation on jd_clean.jsonl → jd_llm_labeled.jsonl
  export-review        Export 150-record human review CSV + guide
  import-review        Merge filled CSV → jd_labeled.jsonl (final)
  analyze-consistency  LLM vs human consistency report + confusion matrices
  analyze-distribution Distribution analysis + acceptance rule check on jd_labeled.jsonl
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import typer

app = typer.Typer(
    name="kb-label",
    help="LLM annotation pipeline for JD labeling.",
    add_completion=False,
)

# Project root: knowledge-base/  (three levels up from this file)
_PROJECT_ROOT = Path(__file__).parent.parent.parent.parent


def _resolve(p: Path) -> Path:
    """Make path absolute relative to project root if not already absolute."""
    return p if p.is_absolute() else _PROJECT_ROOT / p


# ---------------------------------------------------------------------------
# llm-annotate
# ---------------------------------------------------------------------------

@app.command("llm-annotate")
def llm_annotate(
    input_file: Path = typer.Option(
        Path("data/clean/jd_clean.jsonl"),
        "--input", "-i",
        help="Path to jd_clean.jsonl",
    ),
    output_file: Path = typer.Option(
        Path("data/labeled/jd_llm_labeled.jsonl"),
        "--output", "-o",
        help="Output path for jd_llm_labeled.jsonl",
    ),
    model: str = typer.Option("deepseek-chat", "--model", "-m",
                              help="Model name (e.g. deepseek-chat, doubao-pro-4k)"),
    concurrency: int = typer.Option(5, "--concurrency", "-c"),
    temperature: float = typer.Option(0.0, "--temperature"),
    base_url: str = typer.Option(
        None, "--base-url",
        help="LLM API base URL (overrides LLM_BASE_URL env var). "
             "DeepSeek: https://api.deepseek.com/v1",
    ),
    api_key: str = typer.Option(
        None, "--api-key",
        help="LLM API key (overrides LLM_API_KEY env var)",
    ),
):
    """Annotate all records in jd_clean.jsonl with LLM labels.

    Example (DeepSeek):

    \b
      kb-label llm-annotate \\
        --model deepseek-chat \\
        --base-url https://api.deepseek.com/v1 \\
        --api-key sk-xxxxxxxxxxxx
    """
    try:
        from openai import AsyncOpenAI  # noqa: PLC0415
    except ImportError:
        typer.echo("openai package not installed. Run: uv sync --extra label", err=True)
        raise typer.Exit(1)

    from kb_builder.labeling.llm_annotator import LLMAnnotator  # noqa: PLC0415

    in_path = _resolve(input_file)
    out_path = _resolve(output_file)

    if not in_path.exists():
        typer.echo(f"Input file not found: {in_path}", err=True)
        raise typer.Exit(1)

    # CLI args take precedence over env vars
    resolved_base_url = base_url or os.environ.get("LLM_BASE_URL")
    resolved_api_key  = api_key  or os.environ.get("LLM_API_KEY")

    if not resolved_api_key:
        typer.echo(
            "No API key supplied. Use --api-key or set the LLM_API_KEY environment variable.",
            err=True,
        )
        raise typer.Exit(1)

    client = AsyncOpenAI(base_url=resolved_base_url, api_key=resolved_api_key)

    annotator = LLMAnnotator(client=client, model=model, temperature=temperature)

    typer.echo(f"Loading records from: {in_path}")
    jds = annotator.load_clean_jsonl(in_path)
    typer.echo(f"Loaded {len(jds)} records. Annotating with model={model}, concurrency={concurrency}")

    results = asyncio.run(annotator.annotate_batch(jds, concurrency=concurrency))
    annotator.write_labeled_jsonl(results, out_path)
    typer.echo(f"Wrote {len(results)} labeled records to: {out_path}")


# ---------------------------------------------------------------------------
# export-review
# ---------------------------------------------------------------------------

@app.command("export-review")
def export_review(
    llm_labeled: Path = typer.Option(
        Path("data/labeled/jd_llm_labeled.jsonl"),
        "--input", "-i",
        help="Path to jd_llm_labeled.jsonl",
    ),
    output_dir: Path = typer.Option(
        Path("data/labeled/review"),
        "--output-dir", "-o",
        help="Directory for review CSV and guide",
    ),
    low_conf_count: int = typer.Option(100, "--low-conf-count"),
    random_count: int = typer.Option(50, "--random-count"),
    seed: int = typer.Option(42, "--seed"),
):
    """Export 150-record human review CSV and annotation guide."""
    from kb_builder.labeling.human_review_exporter import export_review as _export  # noqa: PLC0415

    in_path = _resolve(llm_labeled)
    out_dir = _resolve(output_dir)

    if not in_path.exists():
        typer.echo(f"Input file not found: {in_path}", err=True)
        raise typer.Exit(1)

    csv_path, guide_path = _export(
        in_path, out_dir,
        low_confidence_count=low_conf_count,
        random_sample_count=random_count,
        seed=seed,
    )
    typer.echo(f"CSV:   {csv_path}")
    typer.echo(f"Guide: {guide_path}")


# ---------------------------------------------------------------------------
# import-review
# ---------------------------------------------------------------------------

@app.command("import-review")
def import_review(
    llm_labeled: Path = typer.Option(
        Path("data/labeled/jd_llm_labeled.jsonl"),
        "--llm-labeled", "-l",
        help="Path to jd_llm_labeled.jsonl",
    ),
    filled_csv: Path = typer.Option(
        Path("data/labeled/review/human_review_queue_v1_filled.csv"),
        "--filled-csv", "-f",
        help="Path to the filled review CSV",
    ),
    output_file: Path = typer.Option(
        Path("data/labeled/jd_labeled.jsonl"),
        "--output", "-o",
        help="Destination path for jd_labeled.jsonl",
    ),
):
    """Merge human corrections into jd_labeled.jsonl (final)."""
    from kb_builder.labeling.human_review_importer import import_review as _import  # noqa: PLC0415

    llm_path = _resolve(llm_labeled)
    csv_path = _resolve(filled_csv)
    out_path = _resolve(output_file)

    for p in (llm_path, csv_path):
        if not p.exists():
            typer.echo(f"File not found: {p}", err=True)
            raise typer.Exit(1)

    total, corrected = _import(llm_path, csv_path, out_path)
    typer.echo(f"Merged {total} records ({corrected} corrected) → {out_path}")


# ---------------------------------------------------------------------------
# analyze-consistency
# ---------------------------------------------------------------------------

@app.command("analyze-consistency")
def analyze_consistency(
    labeled_file: Path = typer.Option(
        Path("data/labeled/jd_labeled.jsonl"),
        "--input", "-i",
        help="Path to jd_labeled.jsonl",
    ),
    output_dir: Path = typer.Option(
        Path("data/labeled/reports"),
        "--output-dir", "-o",
    ),
):
    """Compute LLM vs human consistency metrics and confusion matrices."""
    from kb_builder.labeling.consistency_analyzer import analyze_consistency as _analyze  # noqa: PLC0415

    in_path = _resolve(labeled_file)
    out_dir = _resolve(output_dir)

    if not in_path.exists():
        typer.echo(f"Input file not found: {in_path}", err=True)
        raise typer.Exit(1)

    result = _analyze(in_path, out_dir)
    typer.echo(f"Reviewed records : {result['reviewed_count']}")
    typer.echo(f"Correction rate  : {result['correction_rate']:.1%}")
    for field, acc in result.get("per_field_accuracy", {}).items():
        typer.echo(f"  {field:12s}: {acc:.1%}")
    typer.echo(f"Report written to: {out_dir / 'consistency_report.md'}")


# ---------------------------------------------------------------------------
# analyze-distribution
# ---------------------------------------------------------------------------

@app.command("analyze-distribution")
def analyze_distribution(
    labeled_file: Path = typer.Option(
        Path("data/labeled/jd_labeled.jsonl"),
        "--input", "-i",
        help="Path to jd_labeled.jsonl",
    ),
    output_dir: Path = typer.Option(
        Path("data/labeled/reports"),
        "--output-dir", "-o",
    ),
):
    """
    Distribution analysis on jd_labeled.jsonl.

    Enforces 4 acceptance rules:
      1. 500 total records
      2. Each job_type has 80–120 records
      3. Each level has >=50 records
      4. Each channel has >=50 records
    """
    import json  # noqa: PLC0415
    from collections import Counter  # noqa: PLC0415

    in_path = _resolve(labeled_file)
    out_dir = _resolve(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if not in_path.exists():
        typer.echo(f"Input file not found: {in_path}", err=True)
        raise typer.Exit(1)

    records = []
    with open(in_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    pass

    total = len(records)

    def get_label(r, field):
        return r.get("labels", {}).get(field, "unknown")

    job_type_counts = Counter(get_label(r, "job_type") for r in records)
    level_counts = Counter(get_label(r, "level") for r in records)
    channel_counts = Counter(get_label(r, "channel") for r in records)
    locale_counts = Counter(get_label(r, "locale") for r in records)

    # Acceptance checks
    violations = []
    if total != 500:
        violations.append(f"Total records = {total}, expected 500")
    for jt, cnt in job_type_counts.items():
        if not (80 <= cnt <= 120):
            violations.append(f"job_type={jt}: {cnt} records (expected 80–120)")
    for lv, cnt in level_counts.items():
        if cnt < 50:
            violations.append(f"level={lv}: {cnt} records (expected >=50)")
    for ch, cnt in channel_counts.items():
        if cnt < 50:
            violations.append(f"channel={ch}: {cnt} records (expected >=50)")

    # Report
    report_lines = [
        "# Final Distribution Report",
        "",
        f"**Total records**: {total}",
        "",
        "## job_type distribution",
        "",
        "| job_type | count |",
        "|----------|-------|",
    ]
    for jt, cnt in sorted(job_type_counts.items()):
        report_lines.append(f"| {jt} | {cnt} |")

    report_lines += [
        "",
        "## level distribution",
        "",
        "| level | count |",
        "|-------|-------|",
    ]
    for lv, cnt in sorted(level_counts.items()):
        report_lines.append(f"| {lv} | {cnt} |")

    report_lines += [
        "",
        "## channel distribution",
        "",
        "| channel | count |",
        "|---------|-------|",
    ]
    for ch, cnt in sorted(channel_counts.items()):
        report_lines.append(f"| {ch} | {cnt} |")

    report_lines += [
        "",
        "## locale distribution",
        "",
        "| locale | count |",
        "|--------|-------|",
    ]
    for lo, cnt in sorted(locale_counts.items()):
        report_lines.append(f"| {lo} | {cnt} |")

    if violations:
        report_lines += [
            "",
            "## Acceptance rule violations",
            "",
        ]
        for v in violations:
            report_lines.append(f"- {v}")
    else:
        report_lines += [
            "",
            "## Acceptance rules: ALL PASSED",
        ]

    report_path = out_dir / "final_distribution_report.md"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")

    typer.echo(f"Total: {total}")
    for jt, cnt in sorted(job_type_counts.items()):
        typer.echo(f"  job_type={jt}: {cnt}")
    if violations:
        typer.echo("\nViolations:", err=True)
        for v in violations:
            typer.echo(f"  {v}", err=True)
    else:
        typer.echo("All acceptance rules passed.")
    typer.echo(f"Report: {report_path}")


if __name__ == "__main__":
    app()
