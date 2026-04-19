"""
Hybrid retriever combining dense (HNSW) and sparse (BM25) search via
Milvus Reciprocal Rank Fusion (RRF).

Usage:
    retriever = HybridRetriever(collection_name=CollectionName.JD_KB)
    results = await retriever.search("React TypeScript", top_k=5)
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from pymilvus import AnnSearchRequest, RRFRanker, WeightedRanker

from app.retrieval.client import get_milvus_client
from app.retrieval.collections import CollectionName, EMBEDDING_DIM
from app.retrieval.embedder import get_embedder


@dataclass
class RetrievalResult:
    doc_id: str
    text: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)
    dense_score: float = 0.0
    sparse_score: float = 0.0
    latency_ms: float = 0.0


# Scalar fields returned in every search result (beyond doc_id / text / distance)
_JD_OUTPUT_FIELDS = [
    "source_id", "chunk_index", "chunk_type",
    "company", "position", "location", "level",
    "job_type", "sub_type", "locale", "channel",
]
_INTERVIEW_OUTPUT_FIELDS = [
    "source_id", "chunk_index",
    "role", "stage", "company", "position", "level",
    "year", "outcome", "prev_turn_text", "next_turn_text",
]
_USER_OUTPUT_FIELDS = [
    "source_id", "chunk_index",
    "user_id", "section", "section_title", "doc_type",
]
_OUTPUT_FIELDS: dict[CollectionName, list[str]] = {
    CollectionName.JD_KB: _JD_OUTPUT_FIELDS,
    CollectionName.INTERVIEW_KB: _INTERVIEW_OUTPUT_FIELDS,
    CollectionName.USER_KB: _USER_OUTPUT_FIELDS,
}


def _build_filter_expr(filters: dict[str, Any] | None) -> str:
    """Convert a flat dict of field=value pairs to a Milvus filter expression."""
    if not filters:
        return ""
    parts = []
    for k, v in filters.items():
        if isinstance(v, str):
            escaped = v.replace('"', '\\"')
            parts.append(f'{k} == "{escaped}"')
        elif isinstance(v, int | float):
            parts.append(f"{k} == {v}")
        elif isinstance(v, list):
            vals = ", ".join(f'"{x}"' if isinstance(x, str) else str(x) for x in v)
            parts.append(f"{k} in [{vals}]")
    return " and ".join(parts)


class HybridRetriever:
    """
    Hybrid (dense + sparse) retriever for a single Milvus collection.

    Args:
        collection_name: Target collection enum value.
        dense_weight: Weight for dense results in WeightedRanker (0–1).
        sparse_weight: Weight for sparse results (0–1).
        use_rrf: If True use RRF ranker; if False use WeightedRanker.
    """

    def __init__(
        self,
        collection_name: CollectionName,
        dense_weight: float = 0.7,
        sparse_weight: float = 0.3,
        use_rrf: bool = True,
    ) -> None:
        self.collection = collection_name.value
        self.dense_weight = dense_weight
        self.sparse_weight = sparse_weight
        self.use_rrf = use_rrf
        self._output_fields = _OUTPUT_FIELDS[collection_name]

    def search(
        self,
        query: str,
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> list[RetrievalResult]:
        """
        Synchronous hybrid search.

        Returns RetrievalResult list sorted by hybrid score (descending).
        """
        t0 = time.monotonic()
        client = get_milvus_client()
        embedder = get_embedder()

        dense_vec, sparse_vec = embedder.embed_one(query)
        filter_expr = _build_filter_expr(filters)

        # Dense ANN request
        dense_req = AnnSearchRequest(
            data=[dense_vec],
            anns_field="embedding",
            param={"metric_type": "COSINE", "params": {"ef": 100}},
            limit=top_k * 2,
            expr=filter_expr or None,
        )

        # Sparse ANN request
        sparse_req = AnnSearchRequest(
            data=[sparse_vec],
            anns_field="sparse",
            param={"metric_type": "IP", "params": {"drop_ratio_search": 0.2}},
            limit=top_k * 2,
            expr=filter_expr or None,
        )

        ranker = RRFRanker(k=60) if self.use_rrf else WeightedRanker(
            self.dense_weight, self.sparse_weight
        )

        output_fields = ["text"] + self._output_fields

        try:
            raw = client.hybrid_search(
                collection_name=self.collection,
                reqs=[dense_req, sparse_req],
                ranker=ranker,
                limit=top_k,
                output_fields=output_fields,
            )
        except Exception as exc:
            # Graceful degradation: fall back to dense-only search
            raw = client.search(
                collection_name=self.collection,
                data=[dense_vec],
                anns_field="embedding",
                search_params={"metric_type": "COSINE", "params": {"ef": 100}},
                limit=top_k,
                filter=filter_expr or None,
                output_fields=output_fields,
            )

        elapsed_ms = (time.monotonic() - t0) * 1000

        results: list[RetrievalResult] = []
        hits = raw[0] if raw else []
        for hit in hits:
            entity = hit.get("entity", hit) if isinstance(hit, dict) else hit.entity
            metadata: dict[str, Any] = {}
            for f in self._output_fields:
                val = entity.get(f) if isinstance(entity, dict) else getattr(entity, f, None)
                if val is not None:
                    metadata[f] = val
            doc_id = hit.get("id", "") if isinstance(hit, dict) else hit.id
            score = hit.get("distance", 0.0) if isinstance(hit, dict) else hit.distance
            text = entity.get("text", "") if isinstance(entity, dict) else getattr(entity, "text", "")
            results.append(
                RetrievalResult(
                    doc_id=str(doc_id),
                    text=text,
                    score=float(score),
                    metadata=metadata,
                    latency_ms=elapsed_ms,
                )
            )

        return results
