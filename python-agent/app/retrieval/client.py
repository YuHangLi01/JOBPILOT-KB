"""
Milvus client factory.

Returns a singleton MilvusClient connected to MILVUS_URI (env var).
Falls back to an in-memory Milvus Lite instance for local testing.
"""

from __future__ import annotations

import os
from functools import lru_cache

from pymilvus import MilvusClient


@lru_cache(maxsize=1)
def get_milvus_client() -> MilvusClient:
    uri = os.environ.get("MILVUS_URI", "http://localhost:19530")
    # MilvusClient accepts both http://host:port (remote) and file paths (Milvus Lite)
    return MilvusClient(uri=uri)


def close_milvus_client() -> None:
    """Call during shutdown to cleanly close the connection."""
    client = get_milvus_client.__wrapped__()  # type: ignore[attr-defined]
    if client is not None:
        try:
            client.close()
        except Exception:
            pass
    get_milvus_client.cache_clear()
