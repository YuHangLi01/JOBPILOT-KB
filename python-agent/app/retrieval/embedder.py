"""
Embedding client wrapping BAAI/bge-m3 via FlagEmbedding.

Dense output: 1024-dimensional float vector.
Sparse output: dict[int, float] suitable for Milvus SPARSE_FLOAT_VECTOR.

Falls back to a zero-vector stub when FlagEmbedding is not installed,
so the rest of the codebase can import without GPU/model dependencies.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

import numpy as np

EMBEDDING_DIM = 1024
_DEFAULT_MODEL = "BAAI/bge-m3"


class _StubEmbedder:
    """No-op embedder used when FlagEmbedding is unavailable (e.g. in CI)."""

    def embed(self, texts: list[str]) -> tuple[list[list[float]], list[dict[int, float]]]:
        dense = [([0.0] * EMBEDDING_DIM) for _ in texts]
        sparse = [{0: 1.0} for _ in texts]
        return dense, sparse

    def embed_one(self, text: str) -> tuple[list[float], dict[int, float]]:
        d, s = self.embed([text])
        return d[0], s[0]


class BGEEmbedder:
    """
    Wraps FlagEmbedding BGEM3FlagModel for dense + sparse embedding.

    Usage:
        embedder = BGEEmbedder()
        dense_vecs, sparse_vecs = embedder.embed(["text 1", "text 2"])
    """

    def __init__(
        self,
        model_name: str = _DEFAULT_MODEL,
        use_fp16: bool = True,
        batch_size: int = 32,
    ) -> None:
        hf_endpoint = os.environ.get("HF_ENDPOINT", "")
        if hf_endpoint:
            os.environ.setdefault("HF_ENDPOINT", hf_endpoint)

        try:
            from FlagEmbedding import BGEM3FlagModel  # type: ignore[import]

            self._model = BGEM3FlagModel(
                model_name,
                use_fp16=use_fp16,
            )
            self._batch_size = batch_size
            self._stub = False
        except ImportError:
            self._model = None
            self._stub = True

    def embed(
        self, texts: list[str]
    ) -> tuple[list[list[float]], list[dict[int, float]]]:
        """
        Return (dense_vectors, sparse_vectors) for a list of texts.

        dense_vectors[i]  : list[float] of length 1024
        sparse_vectors[i] : dict[int, float] BM25-style weights
        """
        if self._stub or self._model is None:
            stub = _StubEmbedder()
            return stub.embed(texts)

        outputs = self._model.encode(
            texts,
            batch_size=self._batch_size,
            max_length=512,
            return_dense=True,
            return_sparse=True,
        )
        dense_vecs: list[list[float]] = outputs["dense_vecs"].tolist()
        sparse_raw: list[dict[int, float]] = []
        for sv in outputs["lexical_weights"]:
            # FlagEmbedding returns {token_id: weight} dicts
            sparse_raw.append({int(k): float(v) for k, v in sv.items()})

        return dense_vecs, sparse_raw

    def embed_one(self, text: str) -> tuple[list[float], dict[int, float]]:
        dense, sparse = self.embed([text])
        return dense[0], sparse[0]


@lru_cache(maxsize=1)
def get_embedder() -> BGEEmbedder:
    """Singleton embedder — model loaded once per process."""
    return BGEEmbedder()
