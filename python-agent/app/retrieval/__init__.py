"""
JobPilot retrieval layer — convenience API for Skills and Agents.

Usage:
    from app.retrieval import search_jd_kb, search_interview_kb, search_user_kb

    results = search_jd_kb("高级前端工程师 React TypeScript", top_k=5)
    results = search_interview_kb("Redux 为什么用", top_k=5, stage="project_deep_dive")
    results = search_user_kb("JobPilot 项目", top_k=3, user_id="u_default")
"""

from __future__ import annotations

from typing import Any

from app.retrieval.collections import CollectionName, create_all_collections
from app.retrieval.retriever import HybridRetriever, RetrievalResult

__all__ = [
    "RetrievalResult",
    "CollectionName",
    "search_jd_kb",
    "search_interview_kb",
    "search_user_kb",
    "ensure_collections",
]


def search_jd_kb(
    query: str,
    top_k: int = 5,
    **filters: Any,
) -> list[RetrievalResult]:
    """
    Search the JD knowledge base.

    Keyword filters are passed directly as Milvus scalar filter expressions.
    Supported filter fields: company, position, level, job_type, sub_type,
                             locale, channel, chunk_type.

    Example:
        search_jd_kb("前端工程师", job_type="tech", sub_type="frontend")
    """
    retriever = HybridRetriever(CollectionName.JD_KB)
    return retriever.search(query, top_k=top_k, filters=filters or None)


def search_interview_kb(
    query: str,
    top_k: int = 5,
    **filters: Any,
) -> list[RetrievalResult]:
    """
    Search the interview knowledge base (individual turns).

    Supported filter fields: company, position, role, stage, outcome, year.

    Example:
        search_interview_kb("React hooks", stage="tech_qa", top_k=10)
    """
    retriever = HybridRetriever(CollectionName.INTERVIEW_KB)
    return retriever.search(query, top_k=top_k, filters=filters or None)


def search_user_kb(
    query: str,
    top_k: int = 5,
    user_id: str = "u_default",
    **filters: Any,
) -> list[RetrievalResult]:
    """
    Search the user knowledge base (resume / portfolio sections).

    Always scoped to a specific user via user_id filter.
    Supported additional filter fields: section, doc_type.

    Example:
        search_user_kb("JobPilot 项目经历", user_id="u_default")
    """
    merged_filters: dict[str, Any] = {"user_id": user_id, **filters}
    retriever = HybridRetriever(CollectionName.USER_KB)
    return retriever.search(query, top_k=top_k, filters=merged_filters)


def ensure_collections() -> None:
    """
    Create all three collections (with HNSW + sparse indexes) if they don't exist.
    Call once at application startup.
    """
    from app.retrieval.client import get_milvus_client

    client = get_milvus_client()
    create_all_collections(client)
