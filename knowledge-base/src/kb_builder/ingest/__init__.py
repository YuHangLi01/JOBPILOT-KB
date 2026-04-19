"""
kb_builder.ingest — ingestion pipeline for the knowledge-base.

Public surface (lazy-imported to avoid requiring pymilvus at test time):
  KBIngester   — high-level orchestrator (ingest_jd, ingest_interviews, ingest_users)
  IngestReport — dataclass returned by each ingestion method
"""

from __future__ import annotations


def __getattr__(name: str):
    if name in ("KBIngester", "IngestReport"):
        from kb_builder.ingest.orchestrator import IngestReport, KBIngester  # noqa: PLC0415
        _globals = {"KBIngester": KBIngester, "IngestReport": IngestReport}
        return _globals[name]
    raise AttributeError(f"module 'kb_builder.ingest' has no attribute {name!r}")


__all__ = ["KBIngester", "IngestReport"]
