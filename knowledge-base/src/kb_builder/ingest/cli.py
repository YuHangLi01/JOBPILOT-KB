"""
kb-ingest CLI — Knowledge Base ingestion pipeline.

Commands:
  ingest-jd          Ingest JD records into jd_kb
  ingest-interviews  Ingest structured interview records into interview_kb
  ingest-users       Ingest user resume Markdown files into user_kb
  rebuild-all        Drop + rebuild all three collections
  stats              Print entity counts for all collections
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Optional

import structlog
import typer
from dotenv import load_dotenv

load_dotenv()

log = structlog.get_logger()
app = typer.Typer(name="kb-ingest", help="Knowledge Base ingestion pipeline (P2.3)")

_DEFAULT_JD = Path("data/labeled/jd_labeled.jsonl")
_DEFAULT_INTERVIEW = Path("data/clean/interview_structured_filtered.jsonl")
_DEFAULT_USER_DIR = Path("data/user_samples")


def _make_ingester(
    milvus_uri: str | None = None,
    jd_path: Path | None = None,
    interview_path: Path | None = None,
    user_dir: Path | None = None,
):
    from kb_builder.ingest.orchestrator import KBIngester
    return KBIngester(
        milvus_uri=milvus_uri,
        jd_path=jd_path,
        interview_path=interview_path,
        user_dir=user_dir,
    )


# ---------------------------------------------------------------------------
# ingest-jd
# ---------------------------------------------------------------------------

@app.command("ingest-jd")
def ingest_jd(
    jd_path: Annotated[
        Path,
        typer.Option("--jd-path", "-j", help="Path to jd_labeled.jsonl"),
    ] = _DEFAULT_JD,
    milvus_uri: Annotated[
        Optional[str],
        typer.Option("--milvus-uri", help="Milvus server URI"),
    ] = None,
    drop_existing: Annotated[
        bool,
        typer.Option("--drop", help="Drop existing collection before ingest"),
    ] = False,
) -> None:
    """Ingest labeled JD records into the jd_kb Milvus collection."""
    ingester = _make_ingester(milvus_uri=milvus_uri, jd_path=jd_path)
    report = ingester.ingest_jd(drop_existing=drop_existing)
    typer.echo(report.summary())
    if report.errors:
        typer.echo(f"  errors ({len(report.errors)}):")
        for e in report.errors[:10]:
            typer.echo(f"    {e}")
    if report.chunks_inserted == 0:
        raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# ingest-interviews
# ---------------------------------------------------------------------------

@app.command("ingest-interviews")
def ingest_interviews(
    interview_path: Annotated[
        Path,
        typer.Option("--interview-path", "-i", help="Path to interview_structured_filtered.jsonl"),
    ] = _DEFAULT_INTERVIEW,
    milvus_uri: Annotated[
        Optional[str],
        typer.Option("--milvus-uri", help="Milvus server URI"),
    ] = None,
    drop_existing: Annotated[
        bool,
        typer.Option("--drop", help="Drop existing collection before ingest"),
    ] = False,
) -> None:
    """Ingest structured interview records into the interview_kb Milvus collection."""
    ingester = _make_ingester(milvus_uri=milvus_uri, interview_path=interview_path)
    report = ingester.ingest_interviews(drop_existing=drop_existing)
    typer.echo(report.summary())
    if report.errors:
        typer.echo(f"  errors ({len(report.errors)}):")
        for e in report.errors[:10]:
            typer.echo(f"    {e}")
    if report.chunks_inserted == 0:
        raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# ingest-users
# ---------------------------------------------------------------------------

@app.command("ingest-users")
def ingest_users(
    user_dir: Annotated[
        Path,
        typer.Option("--user-dir", "-u", help="Directory containing user resume .md files"),
    ] = _DEFAULT_USER_DIR,
    milvus_uri: Annotated[
        Optional[str],
        typer.Option("--milvus-uri", help="Milvus server URI"),
    ] = None,
    drop_existing: Annotated[
        bool,
        typer.Option("--drop", help="Drop existing collection before ingest"),
    ] = False,
) -> None:
    """Ingest user resume Markdown files into the user_kb Milvus collection."""
    ingester = _make_ingester(milvus_uri=milvus_uri, user_dir=user_dir)
    report = ingester.ingest_users(drop_existing=drop_existing)
    typer.echo(report.summary())
    if report.errors:
        typer.echo(f"  errors ({len(report.errors)}):")
        for e in report.errors[:10]:
            typer.echo(f"    {e}")
    if report.chunks_inserted == 0:
        raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# rebuild-all
# ---------------------------------------------------------------------------

@app.command("rebuild-all")
def rebuild_all(
    milvus_uri: Annotated[
        Optional[str],
        typer.Option("--milvus-uri", help="Milvus server URI"),
    ] = None,
    jd_path: Annotated[
        Path,
        typer.Option("--jd-path", "-j", help="Path to jd_labeled.jsonl"),
    ] = _DEFAULT_JD,
    interview_path: Annotated[
        Path,
        typer.Option("--interview-path", "-i", help="Path to interview_structured_filtered.jsonl"),
    ] = _DEFAULT_INTERVIEW,
    user_dir: Annotated[
        Path,
        typer.Option("--user-dir", "-u", help="Directory containing user resume .md files"),
    ] = _DEFAULT_USER_DIR,
) -> None:
    """Drop and rebuild all three Milvus collections from scratch."""
    ingester = _make_ingester(
        milvus_uri=milvus_uri,
        jd_path=jd_path,
        interview_path=interview_path,
        user_dir=user_dir,
    )
    reports = ingester.rebuild_all()
    any_failed = False
    for r in reports:
        typer.echo(r.summary())
        if r.errors:
            typer.echo(f"  errors ({len(r.errors)}):")
            for e in r.errors[:5]:
                typer.echo(f"    {e}")
        if r.chunks_inserted == 0:
            any_failed = True
    if any_failed:
        raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# stats
# ---------------------------------------------------------------------------

@app.command("stats")
def stats(
    milvus_uri: Annotated[
        Optional[str],
        typer.Option("--milvus-uri", help="Milvus server URI"),
    ] = None,
) -> None:
    """Print entity counts for all knowledge-base collections."""
    ingester = _make_ingester(milvus_uri=milvus_uri)
    counts = ingester.stats()
    for col, count in counts.items():
        status = f"{count:,}" if count >= 0 else "NOT FOUND"
        typer.echo(f"  {col:<20} {status}")
