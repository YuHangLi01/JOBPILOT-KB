"""
kb-interview CLI — interview dataset pipeline.

Commands:
  sync-repos         Clone / verify all GitHub repos in interview_sources.yaml
  ingest             Ingest raw interviews from one or all sources
  structurize        Call LLM to convert RawInterview → StructuredInterview
  filter             Apply quality filter + source caps
  sample-for-review  Export stratified sample for human review
  analyze            Generate distribution report + PNG charts
"""

from __future__ import annotations

import asyncio
import json
from collections import Counter
from pathlib import Path
from typing import Annotated, Optional

import structlog
import typer
import yaml
from dotenv import load_dotenv

load_dotenv()  # load .env from cwd or any parent directory

log = structlog.get_logger()
app = typer.Typer(name="kb-interview", help="Interview dataset pipeline (P2.1-R)")

_DEFAULT_CONFIG = Path("configs/interview_sources.yaml")
_GITHUB_ROOT = Path("data/raw/external/github")
_KAGGLE_ROOT = Path("data/raw/external/kaggle")


# ---------------------------------------------------------------------------
# sync-repos
# ---------------------------------------------------------------------------

@app.command("sync-repos")
def sync_repos(
    config: Annotated[Path, typer.Option("--config")] = _DEFAULT_CONFIG,
) -> None:
    """Clone / verify all GitHub repos listed in interview_sources.yaml."""
    from kb_builder.sources.github_repo_loader import sync_repos as _sync

    typer.echo(f"Syncing repos from {config} ...")
    manifest = _sync(config_path=config, clone_root=_GITHUB_ROOT)
    for entry in manifest.all():
        typer.echo(
            f"  {entry.repo:50s} [{entry.commit_hash[:8]}] "
            f"license={entry.license_type}"
        )
    typer.echo(f"\nManifest saved: {_GITHUB_ROOT / '_manifest.json'}")


# ---------------------------------------------------------------------------
# ingest
# ---------------------------------------------------------------------------

@app.command("ingest")
def ingest(
    source: Annotated[
        Optional[str],
        typer.Option("--source", help="github | kaggle | hf | synthetic"),
    ] = None,
    all_sources: Annotated[bool, typer.Option("--all")] = False,
    output_dir: Annotated[Path, typer.Option("--output-dir")] = Path("data/raw"),
    output: Annotated[Optional[Path], typer.Option("--output")] = None,
    config: Annotated[Path, typer.Option("--config")] = _DEFAULT_CONFIG,
    existing_count: Annotated[
        int, typer.Option("--existing-count", help="Already-ingested count (for synthetic trigger)")
    ] = 0,
) -> None:
    """Ingest raw interview records from the specified source(s)."""
    sources = _resolve_sources(source, all_sources)
    all_records = []

    for src in sources:
        records = _ingest_source(src, config, existing_count)
        all_records.extend(records)

        if not all_sources and output:
            _write_raw_jsonl(records, output)
            typer.echo(f"[{src}] Written {len(records)} records → {output}")
        elif all_sources:
            out = output_dir / f"interview_{src}.jsonl"
            _write_raw_jsonl(records, out)
            typer.echo(f"[{src}] Written {len(records)} records → {out}")

    if all_sources:
        combined = output_dir / "interview_all.jsonl"
        _write_raw_jsonl(all_records, combined)
        typer.echo(f"\nCombined: {len(all_records)} records → {combined}")


def _resolve_sources(source: Optional[str], all_sources: bool) -> list[str]:
    if all_sources:
        return ["github", "kaggle", "hf"]
    if source:
        return [source]
    raise typer.BadParameter("Provide --source or --all")


def _ingest_source(
    src: str,
    config: Path,
    existing_count: int,
) -> list:
    from kb_builder.schema import RawInterview

    if src == "github":
        from kb_builder.sources.github_repo_loader import (
            iter_markdown_files,
            _DEFAULT_CLONE_ROOT,
        )
        from kb_builder.sources.markdown_parser import parse_markdown_file
        from kb_builder.sources.repo_manifest import RepoManifest

        cfg = yaml.safe_load(config.read_text(encoding="utf-8"))
        manifest = RepoManifest(path=_DEFAULT_CLONE_ROOT / "_manifest.json")
        records = []
        for repo_cfg in cfg.get("github_repos", []):
            repo_name = repo_cfg["name"]
            entry = manifest.get(repo_name)
            if entry is None:
                log.warning("ingest.repo_not_cloned", repo=repo_name)
                continue
            md_files = iter_markdown_files(repo_name, config_path=config)
            for md_file in md_files:
                for raw in parse_markdown_file(md_file, repo_name, entry.commit_hash):
                    records.append(raw)
        return records

    elif src == "kaggle":
        from kb_builder.sources.kaggle_loader import KaggleInterviewLoader
        loader = KaggleInterviewLoader(config_path=config)
        return loader.ingest()

    elif src == "hf":
        from kb_builder.sources.hf_dataset_loader import HFInterviewLoader
        loader = HFInterviewLoader(config_path=config)
        return loader.ingest()

    elif src == "synthetic":
        from kb_builder.sources.synthetic_generator import SyntheticInterviewGenerator
        gen = SyntheticInterviewGenerator(config_path=config)
        if not gen.should_generate(existing_count):
            typer.echo("[synthetic] A+B sufficient, skipping generation")
            return []
        n = gen.how_many(existing_count)
        typer.echo(f"[synthetic] Generating {n} records ...")
        return asyncio.run(gen.generate_batch(n))

    else:
        raise typer.BadParameter(f"Unknown source: {src}")


def _write_raw_jsonl(records: list, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(r.model_dump_json() + "\n")


# ---------------------------------------------------------------------------
# structurize
# ---------------------------------------------------------------------------

@app.command("structurize")
def structurize(
    input_path: Annotated[Path, typer.Option("--input")],
    output: Annotated[Path, typer.Option("--output")] = Path(
        "data/clean/interview_structured.jsonl"
    ),
    model: Annotated[str, typer.Option("--model")] = "doubao-pro-4k",
    concurrency: Annotated[int, typer.Option("--concurrency")] = 3,
    target_count: Annotated[int, typer.Option("--target-count")] = 350,
    base_url: Annotated[Optional[str], typer.Option("--base-url")] = None,
    api_key: Annotated[Optional[str], typer.Option("--api-key")] = None,
) -> None:
    """Convert RawInterview JSONL → StructuredInterview JSONL via LLM."""
    import os
    from kb_builder.sources.github_repo_loader import _DEFAULT_CLONE_ROOT
    from kb_builder.structurizing.structurizer import (
        InterviewStructurizer,
        load_raw_jsonl,
        write_structured_jsonl,
    )

    if base_url:
        os.environ["LLM_BASE_URL"] = base_url
    if api_key:
        os.environ["LLM_API_KEY"] = api_key

    # Load all raw records from file or directory
    if input_path.is_dir():
        raws = []
        for f in sorted(input_path.glob("interview_*.jsonl")):
            raws.extend(load_raw_jsonl(f))
    else:
        raws = load_raw_jsonl(input_path)

    typer.echo(f"Loaded {len(raws)} raw records")

    if not raws:
        typer.echo("No raw records found. Run `kb-interview ingest` first.")
        raise typer.Exit(1)

    # Truncate to 150% of target to avoid over-calling the LLM
    if len(raws) > target_count * 2:
        import random
        random.seed(42)
        random.shuffle(raws)
        raws = raws[:target_count * 2]
        typer.echo(f"Capped to {len(raws)} records for structurization")

    # Clear any existing output before checkpointing
    if output.exists():
        output.unlink()

    structurizer = InterviewStructurizer(model=model)
    structured = asyncio.run(
        structurizer.structurize_batch(raws, concurrency=concurrency, output_path=output)
    )

    write_structured_jsonl(structured, output)
    typer.echo(f"\nStructurized: {len(structured)}/{len(raws)} records → {output}")


# ---------------------------------------------------------------------------
# filter
# ---------------------------------------------------------------------------

@app.command("filter")
def filter_cmd(
    input_path: Annotated[Path, typer.Option("--input")],
    output: Annotated[Path, typer.Option("--output")] = Path(
        "data/clean/interview_structured_filtered.jsonl"
    ),
    min_turns: Annotated[int, typer.Option("--min-turns")] = 4,
    min_quality: Annotated[float, typer.Option("--min-quality")] = 0.5,
) -> None:
    """Apply quality filter and source proportion caps."""
    from kb_builder.schema import StructuredInterview
    from kb_builder.structurizing.quality_filter import filter_interviews

    records: list[StructuredInterview] = []
    with open(input_path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(StructuredInterview.model_validate_json(line))

    filtered, stats = filter_interviews(
        records, min_turns=min_turns, min_quality=min_quality
    )

    with open(output, "w", encoding="utf-8") as f:
        for r in filtered:
            f.write(r.model_dump_json() + "\n")

    typer.echo(
        f"\nFilter stats:\n"
        f"  Input         : {stats.total_in}\n"
        f"  Dropped turns : {stats.dropped_turns}\n"
        f"  Dropped stage : {stats.dropped_stage}\n"
        f"  Dropped quality: {stats.dropped_quality}\n"
        f"  Dropped company: {stats.dropped_company}\n"
        f"  Dropped content: {stats.dropped_content}\n"
        f"  Dropped dedup : {stats.dropped_dedup}\n"
        f"  Dropped caps  : {stats.dropped_source_cap}\n"
        f"  Output        : {stats.total_out}\n"
    )
    if stats.violations:
        for v in stats.violations:
            typer.echo(v)
    typer.echo(f"Written → {output}")


# ---------------------------------------------------------------------------
# sample-for-review
# ---------------------------------------------------------------------------

@app.command("sample-for-review")
def sample_for_review(
    input_path: Annotated[Path, typer.Option("--input")],
    output: Annotated[Path, typer.Option("--output")] = Path(
        "data/clean/interview_sample_review.md"
    ),
    count: Annotated[int, typer.Option("--count")] = 30,
    seed: Annotated[int, typer.Option("--seed")] = 42,
    raw_dir: Annotated[Path, typer.Option("--raw-dir")] = Path("data/raw"),
) -> None:
    """Export stratified sample for human review."""
    from kb_builder.schema import StructuredInterview, RawInterview
    from kb_builder.structurizing.human_sampling import (
        stratified_sample,
        export_review_markdown,
    )

    records: list[StructuredInterview] = []
    with open(input_path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(StructuredInterview.model_validate_json(line))

    # Load raw records for raw_text display
    raw_lookup: dict[str, RawInterview] = {}
    for raw_file in raw_dir.glob("interview_*.jsonl"):
        with open(raw_file, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = RawInterview.model_validate_json(line)
                    raw_lookup[r.interview_id] = r

    samples = stratified_sample(records, n=count, seed=seed)
    export_review_markdown(samples, raw_lookup, output)
    typer.echo(f"Exported {len(samples)} samples → {output}")


# ---------------------------------------------------------------------------
# analyze
# ---------------------------------------------------------------------------

@app.command("analyze")
def analyze(
    input_path: Annotated[Path, typer.Option("--input")],
    output_dir: Annotated[Path, typer.Option("--output-dir")] = Path("data/clean"),
) -> None:
    """Generate distribution report and PNG charts."""
    from kb_builder.schema import StructuredInterview
    from kb_builder.structurizing._analyzer import run_analysis

    records: list[StructuredInterview] = []
    with open(input_path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(StructuredInterview.model_validate_json(line))

    run_analysis(records, output_dir)
