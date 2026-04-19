"""
Local BGE-M3 embedder for the kb-ingester service.

Uses FlagEmbedding.BGEM3FlagModel for dense (1024-dim) and sparse vectors.
Falls back to zero vectors when FlagEmbedding is not installed so that the
rest of the ingestion pipeline can still be imported and tested.
"""

from __future__ import annotations

import os
from typing import Any

import numpy as np

try:
    from FlagEmbedding import BGEM3FlagModel  # type: ignore[import]

    _HAS_FLAG = True
except ImportError:
    _HAS_FLAG = False

EMBEDDING_DIM = 1024
_DEFAULT_MODEL = "BAAI/bge-m3"
_BATCH_SIZE = 32


class BGEEmbedder:
    """
    Thin wrapper around BGEM3FlagModel that returns both dense and sparse
    embeddings.  Instantiate once and reuse for the entire ingestion job.
    """

    def __init__(self, model_name: str | None = None, use_fp16: bool = True) -> None:
        self._model_name = model_name or os.getenv("EMBED_MODEL", _DEFAULT_MODEL)

        if _HAS_FLAG:
            self._model: Any = BGEM3FlagModel(
                self._model_name,
                use_fp16=use_fp16,
            )
        else:
            self._model = None

    def embed(self, texts: list[str]) -> tuple[list[list[float]], list[dict[int, float]]]:
        """
        Embed a batch of texts.

        Returns
        -------
        dense : list of 1024-dim float lists (one per text)
        sparse : list of {token_id: weight} dicts (one per text)
        """
        if not texts:
            return [], []

        if self._model is None:
            # Stub: zero vectors
            dense = [[0.0] * EMBEDDING_DIM] * len(texts)
            sparse = [{0: 1.0}] * len(texts)
            return dense, sparse

        output = self._model.encode(
            texts,
            batch_size=_BATCH_SIZE,
            return_dense=True,
            return_sparse=True,
            return_colbert_vecs=False,
        )
        dense = output["dense_vecs"].tolist()
        sparse_raw = output["lexical_weights"]  # list of {token_id: weight}

        # Ensure sparse values are Python floats
        sparse = [
            {int(k): float(v) for k, v in row.items()}
            for row in sparse_raw
        ]
        return dense, sparse
