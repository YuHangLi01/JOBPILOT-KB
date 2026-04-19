"""
Milvus collection schema definitions and creation helpers.

Three collections:
  jd_kb        — JD document chunks
  interview_kb — Individual interview turns
  user_kb      — User resume / portfolio sections

All collections share:
  - doc_id (VARCHAR, primary key)
  - text    (VARCHAR, the chunk text)
  - embedding (FLOAT_VECTOR, dim=1024)
  - sparse  (SPARSE_FLOAT_VECTOR, for BM25)

Each collection adds domain-specific scalar fields used in metadata filtering.
"""

from __future__ import annotations

from enum import Enum

from pymilvus import (
    CollectionSchema,
    DataType,
    FieldSchema,
    MilvusClient,
)

EMBEDDING_DIM = 1024
TEXT_MAX_LEN = 8192
VARCHAR_MAX_LEN = 512


class CollectionName(str, Enum):
    JD_KB = "jd_kb"
    INTERVIEW_KB = "interview_kb"
    USER_KB = "user_kb"


# ---------------------------------------------------------------------------
# Shared base fields
# ---------------------------------------------------------------------------

def _base_fields() -> list[FieldSchema]:
    return [
        FieldSchema("doc_id", DataType.VARCHAR, max_length=128, is_primary=True),
        FieldSchema("text", DataType.VARCHAR, max_length=TEXT_MAX_LEN),
        FieldSchema("embedding", DataType.FLOAT_VECTOR, dim=EMBEDDING_DIM),
        FieldSchema("sparse", DataType.SPARSE_FLOAT_VECTOR),
        FieldSchema("source_id", DataType.VARCHAR, max_length=64),
        FieldSchema("chunk_index", DataType.INT32),
    ]


# ---------------------------------------------------------------------------
# jd_kb schema
# ---------------------------------------------------------------------------

def _jd_kb_schema() -> CollectionSchema:
    fields = _base_fields() + [
        FieldSchema("chunk_type", DataType.VARCHAR, max_length=32),   # responsibilities/requirements/perks/full
        FieldSchema("company", DataType.VARCHAR, max_length=VARCHAR_MAX_LEN),
        FieldSchema("position", DataType.VARCHAR, max_length=VARCHAR_MAX_LEN),
        FieldSchema("location", DataType.VARCHAR, max_length=VARCHAR_MAX_LEN),
        FieldSchema("level", DataType.VARCHAR, max_length=32),
        FieldSchema("job_type", DataType.VARCHAR, max_length=32),
        FieldSchema("sub_type", DataType.VARCHAR, max_length=64),
        FieldSchema("locale", DataType.VARCHAR, max_length=8),
        FieldSchema("channel", DataType.VARCHAR, max_length=16),
    ]
    return CollectionSchema(
        fields=fields,
        description="JD knowledge base — chunked job description documents",
        enable_dynamic_field=False,
    )


# ---------------------------------------------------------------------------
# interview_kb schema
# ---------------------------------------------------------------------------

def _interview_kb_schema() -> CollectionSchema:
    fields = _base_fields() + [
        FieldSchema("role", DataType.VARCHAR, max_length=16),         # interviewer | candidate
        FieldSchema("stage", DataType.VARCHAR, max_length=32),
        FieldSchema("company", DataType.VARCHAR, max_length=VARCHAR_MAX_LEN),
        FieldSchema("position", DataType.VARCHAR, max_length=VARCHAR_MAX_LEN),
        FieldSchema("level", DataType.VARCHAR, max_length=64),
        FieldSchema("year", DataType.INT32),
        FieldSchema("outcome", DataType.VARCHAR, max_length=16),
        FieldSchema("prev_turn_text", DataType.VARCHAR, max_length=TEXT_MAX_LEN),
        FieldSchema("next_turn_text", DataType.VARCHAR, max_length=TEXT_MAX_LEN),
    ]
    return CollectionSchema(
        fields=fields,
        description="Interview knowledge base — individual interview turns with context",
        enable_dynamic_field=False,
    )


# ---------------------------------------------------------------------------
# user_kb schema
# ---------------------------------------------------------------------------

def _user_kb_schema() -> CollectionSchema:
    fields = _base_fields() + [
        FieldSchema("user_id", DataType.VARCHAR, max_length=64),
        FieldSchema("section", DataType.VARCHAR, max_length=32),       # projects/work_experience/education/skills
        FieldSchema("section_title", DataType.VARCHAR, max_length=VARCHAR_MAX_LEN),
        FieldSchema("doc_type", DataType.VARCHAR, max_length=32),      # resume | portfolio_item
    ]
    return CollectionSchema(
        fields=fields,
        description="User knowledge base — resume and portfolio sections",
        enable_dynamic_field=False,
    )


_SCHEMA_FACTORIES = {
    CollectionName.JD_KB: _jd_kb_schema,
    CollectionName.INTERVIEW_KB: _interview_kb_schema,
    CollectionName.USER_KB: _user_kb_schema,
}


# ---------------------------------------------------------------------------
# Index configuration
# ---------------------------------------------------------------------------

DENSE_INDEX_PARAMS = {
    "index_type": "HNSW",
    "metric_type": "COSINE",
    "params": {"M": 16, "efConstruction": 256},
}

SPARSE_INDEX_PARAMS = {
    "index_type": "SPARSE_INVERTED_INDEX",
    "metric_type": "IP",
    "params": {"drop_ratio_build": 0.2},
}


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------

def ensure_collection(client: MilvusClient, name: CollectionName) -> None:
    """
    Create the collection + indexes if it does not already exist.
    Always loads the collection so it is ready for search.
    """
    col = name.value
    if client.has_collection(col):
        client.load_collection(col)
        return

    schema = _SCHEMA_FACTORIES[name]()
    client.create_collection(
        collection_name=col,
        schema=schema,
    )

    # Dense HNSW index
    client.create_index(
        collection_name=col,
        index_params=client.prepare_index_params(),
    )
    # Build dense index
    index_params = client.prepare_index_params()
    index_params.add_index(
        field_name="embedding",
        **DENSE_INDEX_PARAMS,
    )
    index_params.add_index(
        field_name="sparse",
        **SPARSE_INDEX_PARAMS,
    )
    client.create_index(col, index_params)
    client.load_collection(col)


def create_all_collections(client: MilvusClient) -> None:
    """Ensure all three collections exist with correct schema and indexes."""
    for name in CollectionName:
        ensure_collection(client, name)


def drop_collection(client: MilvusClient, name: CollectionName) -> None:
    col = name.value
    if client.has_collection(col):
        client.drop_collection(col)


def drop_all_collections(client: MilvusClient) -> None:
    for name in CollectionName:
        drop_collection(client, name)


def get_collection_stats(client: MilvusClient, name: CollectionName) -> dict:
    col = name.value
    if not client.has_collection(col):
        return {"exists": False, "num_entities": 0}
    stats = client.get_collection_stats(col)
    return {"exists": True, "num_entities": int(stats.get("row_count", 0))}
