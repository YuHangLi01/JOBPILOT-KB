"""
Ingestion orchestrator for the knowledge-base.

Coordinates:
  1. Reading source data (JD JSONL, interview JSONL, user Markdown)
  2. Splitting into chunks via the splitters package
  3. Embedding with BGEEmbedder
  4. Upserting into Milvus

Public API
----------
    from kb_builder.ingest.orchestrator import KBIngester

    ingester = KBIngester()
    report = ingester.ingest_jd()
    report = ingester.ingest_interviews()
    report = ingester.ingest_users()
    report = ingester.rebuild_all()
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import structlog

from kb_builder.ingest.embedder import BGEEmbedder
from kb_builder.ingest.splitters import (
    InterviewChunk,
    JDChunk,
    UserChunk,
    split_interview,
    split_jd,
    split_user_resume,
)
from kb_builder.labeling.schema import LabeledJD
from kb_builder.schema import StructuredInterview

log = structlog.get_logger()

_DEFAULT_MILVUS_URI = "http://localhost:19530"
_DEFAULT_JD_PATH = Path("data/labeled/jd_labeled.jsonl")
_DEFAULT_INTERVIEW_PATH = Path("data/clean/interview_structured_filtered.jsonl")
_DEFAULT_USER_DIR = Path("data/user_samples")
_UPSERT_BATCH = 64


@dataclass
class IngestReport:
    collection: str
    source_records: int = 0
    chunks_produced: int = 0
    chunks_inserted: int = 0
    errors: list[str] = field(default_factory=list)

    def summary(self) -> str:
        return (
            f"[{self.collection}] "
            f"records={self.source_records} "
            f"chunks={self.chunks_produced} "
            f"inserted={self.chunks_inserted} "
            f"errors={len(self.errors)}"
        )


# ---------------------------------------------------------------------------
# Milvus schema name constants (mirrored here to avoid importing python-agent)
# ---------------------------------------------------------------------------

JD_KB = "jd_kb"
INTERVIEW_KB = "interview_kb"
USER_KB = "user_kb"


def _get_milvus_client():  # returns MilvusClient
    try:
        from pymilvus import MilvusClient  # type: ignore[import]
    except ImportError as exc:
        raise ImportError(
            "pymilvus is required for ingestion. Install with: uv sync --extra ingest"
        ) from exc
    uri = os.getenv("MILVUS_URI", _DEFAULT_MILVUS_URI)
    token = os.getenv("MILVUS_TOKEN", "")
    return MilvusClient(uri=uri, token=token) if token else MilvusClient(uri=uri)


def _upsert_batched(
    client,  # MilvusClient
    collection: str,
    rows: list[dict],
    batch_size: int = _UPSERT_BATCH,
) -> int:
    """Insert rows in batches and return total inserted count."""
    inserted = 0
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        client.upsert(collection_name=collection, data=batch)
        inserted += len(batch)
    return inserted


def _ensure_collections(client) -> None:  # client: MilvusClient
    """Import and delegate to python-agent's collection helpers if available,
    otherwise use a minimal local schema bootstrap."""
    try:
        # When running inside the full monorepo docker environment the python-agent
        # wheel is not installed; fall back to a lightweight bootstrap.
        from kb_builder.ingest._schema_bootstrap import bootstrap_collections  # type: ignore[import]
        bootstrap_collections(client)
    except ImportError:
        _bootstrap_collections_minimal(client)


def _bootstrap_collections_minimal(client) -> None:  # client: MilvusClient
    """
    Minimal local bootstrap — collections will be auto-created by Milvus
    on first upsert if auto-id is disabled.  This function just logs a warning.
    """
    existing = set(client.list_collections())
    for name in (JD_KB, INTERVIEW_KB, USER_KB):
        if name not in existing:
            log.warning("collection_missing", collection=name,
                        hint="Run 'python-agent ensure-collections' first or use docker-compose ingest profile")


# ---------------------------------------------------------------------------
# KBIngester
# ---------------------------------------------------------------------------

class KBIngester:
    """
    Orchestrates the full ingestion pipeline for all three knowledge-base collections.
    """

    def __init__(
        self,
        milvus_uri: str | None = None,
        jd_path: Path | None = None,
        interview_path: Path | None = None,
        user_dir: Path | None = None,
        embed_model: str | None = None,
    ) -> None:
        self._uri = milvus_uri or os.getenv("MILVUS_URI", _DEFAULT_MILVUS_URI)
        self._jd_path = jd_path or Path(os.getenv("JD_JSONL", str(_DEFAULT_JD_PATH)))
        self._interview_path = interview_path or Path(
            os.getenv("INTERVIEW_JSONL", str(_DEFAULT_INTERVIEW_PATH))
        )
        self._user_dir = user_dir or Path(os.getenv("USER_SAMPLES_DIR", str(_DEFAULT_USER_DIR)))
        self._embedder = BGEEmbedder(model_name=embed_model)
        self._client = None  # MilvusClient | None, lazy-loaded

    @property
    def client(self):  # -> MilvusClient (lazy import)
        if self._client is None:
            self._client = _get_milvus_client()
        return self._client

    # ------------------------------------------------------------------
    # JD ingestion
    # ------------------------------------------------------------------

    def ingest_jd(self, drop_existing: bool = False) -> IngestReport:
        report = IngestReport(collection=JD_KB)
        if not self._jd_path.exists():
            report.errors.append(f"JD file not found: {self._jd_path}")
            log.error("jd_file_missing", path=str(self._jd_path))
            return report

        if drop_existing and self.client.has_collection(JD_KB):
            self.client.drop_collection(JD_KB)
            log.info("dropped_collection", collection=JD_KB)

        jds: list[LabeledJD] = []
        with self._jd_path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    jds.append(LabeledJD.model_validate_json(line))
                except Exception as exc:
                    report.errors.append(f"parse error: {exc}")
        report.source_records = len(jds)

        all_chunks: list[JDChunk] = []
        for jd in jds:
            try:
                all_chunks.extend(split_jd(jd))
            except Exception as exc:
                report.errors.append(f"split error jd={jd.jd_id}: {exc}")

        report.chunks_produced = len(all_chunks)
        log.info("jd_chunks_produced", n=len(all_chunks))

        rows = self._embed_and_build_jd_rows(all_chunks)
        try:
            report.chunks_inserted = _upsert_batched(self.client, JD_KB, rows)
        except Exception as exc:
            report.errors.append(f"upsert error: {exc}")
            log.error("jd_upsert_failed", error=str(exc))

        log.info("jd_ingest_complete", **{
            "source_records": report.source_records,
            "inserted": report.chunks_inserted,
        })
        return report

    def _embed_and_build_jd_rows(self, chunks: list[JDChunk]) -> list[dict]:
        texts = [c.text for c in chunks]
        dense_vecs, sparse_vecs = self._embedder.embed(texts)
        rows = []
        for chunk, dense, sparse in zip(chunks, dense_vecs, sparse_vecs):
            rows.append({
                "doc_id": chunk.doc_id,
                "text": chunk.text[:8192],
                "embedding": dense,
                "sparse": sparse,
                "source_id": chunk.source_id,
                "chunk_index": chunk.chunk_index,
                "chunk_type": chunk.chunk_type,
                "company": chunk.company[:512] if chunk.company else "",
                "position": chunk.position[:512] if chunk.position else "",
                "location": chunk.location[:512] if chunk.location else "",
                "level": chunk.level[:32] if chunk.level else "",
                "job_type": chunk.job_type[:32] if chunk.job_type else "",
                "sub_type": chunk.sub_type[:64] if chunk.sub_type else "",
                "locale": chunk.locale[:8] if chunk.locale else "",
                "channel": chunk.channel[:16] if chunk.channel else "",
            })
        return rows

    # ------------------------------------------------------------------
    # Interview ingestion
    # ------------------------------------------------------------------

    def ingest_interviews(self, drop_existing: bool = False) -> IngestReport:
        report = IngestReport(collection=INTERVIEW_KB)
        if not self._interview_path.exists():
            report.errors.append(f"Interview file not found: {self._interview_path}")
            log.error("interview_file_missing", path=str(self._interview_path))
            return report

        if drop_existing and self.client.has_collection(INTERVIEW_KB):
            self.client.drop_collection(INTERVIEW_KB)
            log.info("dropped_collection", collection=INTERVIEW_KB)

        interviews: list[StructuredInterview] = []
        with self._interview_path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    interviews.append(StructuredInterview.model_validate_json(line))
                except Exception as exc:
                    report.errors.append(f"parse error: {exc}")
        report.source_records = len(interviews)

        all_chunks: list[tuple[InterviewChunk, str]] = []  # (chunk, outcome)
        for iv in interviews:
            try:
                chunks = split_interview(iv)
                for chunk in chunks:
                    all_chunks.append((chunk, iv.outcome))
            except Exception as exc:
                report.errors.append(f"split error iv={iv.interview_id}: {exc}")

        report.chunks_produced = len(all_chunks)
        log.info("interview_chunks_produced", n=len(all_chunks))

        # Build prev/next turn context maps keyed by doc_id
        # Only applies to non-header chunks (turn_ids is non-empty)
        prev_map: dict[str, str] = {}
        next_map: dict[str, str] = {}
        for iv in interviews:
            turns = iv.turns
            turn_texts = [t.content for t in turns]
            for i, turn in enumerate(turns):
                prev_map[f"iv-{iv.interview_id}-{i + 1}"] = turn_texts[i - 1] if i > 0 else ""
                next_map[f"iv-{iv.interview_id}-{i + 1}"] = turn_texts[i + 1] if i < len(turns) - 1 else ""

        rows = self._embed_and_build_interview_rows(all_chunks, prev_map, next_map)
        try:
            report.chunks_inserted = _upsert_batched(self.client, INTERVIEW_KB, rows)
        except Exception as exc:
            report.errors.append(f"upsert error: {exc}")
            log.error("interview_upsert_failed", error=str(exc))

        log.info("interview_ingest_complete", **{
            "source_records": report.source_records,
            "inserted": report.chunks_inserted,
        })
        return report

    def _embed_and_build_interview_rows(
        self,
        chunk_outcome_pairs: list[tuple[InterviewChunk, str]],
        prev_map: dict[str, str],
        next_map: dict[str, str],
    ) -> list[dict]:
        chunks = [c for c, _ in chunk_outcome_pairs]
        outcomes = [o for _, o in chunk_outcome_pairs]
        texts = [c.text for c in chunks]
        dense_vecs, sparse_vecs = self._embedder.embed(texts)
        rows = []
        for chunk, outcome, dense, sparse in zip(chunks, outcomes, dense_vecs, sparse_vecs):
            rows.append({
                "doc_id": chunk.doc_id,
                "text": chunk.text[:8192],
                "embedding": dense,
                "sparse": sparse,
                "source_id": chunk.source_id,
                "chunk_index": chunk.chunk_index,
                "role": chunk.role[:16] if chunk.role else "",
                "stage": chunk.stage[:32] if chunk.stage else "",
                "company": chunk.company[:512] if chunk.company else "",
                "position": chunk.position[:512] if chunk.position else "",
                "level": chunk.level[:64] if chunk.level else "",
                "year": chunk.year or 0,
                "outcome": outcome[:16] if outcome else "unknown",
                "prev_turn_text": prev_map.get(chunk.doc_id, "")[:8192],
                "next_turn_text": next_map.get(chunk.doc_id, "")[:8192],
            })
        return rows

    # ------------------------------------------------------------------
    # User resume ingestion
    # ------------------------------------------------------------------

    def ingest_users(self, drop_existing: bool = False) -> IngestReport:
        report = IngestReport(collection=USER_KB)
        if not self._user_dir.exists():
            report.errors.append(f"User samples dir not found: {self._user_dir}")
            log.error("user_dir_missing", path=str(self._user_dir))
            return report

        md_files = list(self._user_dir.glob("*.md"))
        if not md_files:
            report.errors.append(f"No .md files in {self._user_dir}")
            return report

        if drop_existing and self.client.has_collection(USER_KB):
            self.client.drop_collection(USER_KB)
            log.info("dropped_collection", collection=USER_KB)

        report.source_records = len(md_files)

        all_chunks: list[UserChunk] = []
        for md_path in md_files:
            try:
                text = md_path.read_text(encoding="utf-8")
                chunks = split_user_resume(
                    markdown_text=text,
                    file_path=md_path,
                    user_id=md_path.stem,
                )
                all_chunks.extend(chunks)
            except Exception as exc:
                report.errors.append(f"split error user={md_path.stem}: {exc}")

        report.chunks_produced = len(all_chunks)
        log.info("user_chunks_produced", n=len(all_chunks))

        rows = self._embed_and_build_user_rows(all_chunks)
        try:
            report.chunks_inserted = _upsert_batched(self.client, USER_KB, rows)
        except Exception as exc:
            report.errors.append(f"upsert error: {exc}")
            log.error("user_upsert_failed", error=str(exc))

        log.info("user_ingest_complete", **{
            "source_records": report.source_records,
            "inserted": report.chunks_inserted,
        })
        return report

    def _embed_and_build_user_rows(self, chunks: list[UserChunk]) -> list[dict]:
        texts = [c.text for c in chunks]
        dense_vecs, sparse_vecs = self._embedder.embed(texts)
        rows = []
        for chunk, dense, sparse in zip(chunks, dense_vecs, sparse_vecs):
            rows.append({
                "doc_id": chunk.doc_id,
                "text": chunk.text[:8192],
                "embedding": dense,
                "sparse": sparse,
                "source_id": chunk.source_id,
                "chunk_index": chunk.chunk_index,
                "user_id": chunk.user_id[:64] if chunk.user_id else "",
                "section": chunk.section[:32] if chunk.section else "full",
                "section_title": chunk.section[:512] if chunk.section else "",
                "doc_type": "resume",
            })
        return rows

    # ------------------------------------------------------------------
    # Compound operations
    # ------------------------------------------------------------------

    def rebuild_all(self) -> list[IngestReport]:
        """Drop and rebuild all three collections."""
        reports = []
        reports.append(self.ingest_jd(drop_existing=True))
        reports.append(self.ingest_interviews(drop_existing=True))
        reports.append(self.ingest_users(drop_existing=True))
        for r in reports:
            log.info("report", summary=r.summary())
        return reports

    def stats(self) -> dict[str, int]:
        """Return entity counts for all three collections."""
        result: dict[str, int] = {}
        for name in (JD_KB, INTERVIEW_KB, USER_KB):
            if self.client.has_collection(name):
                stats = self.client.get_collection_stats(name)
                result[name] = int(stats.get("row_count", 0))
            else:
                result[name] = -1
        return result
