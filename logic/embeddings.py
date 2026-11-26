"""
Embedding models for the RAG pipeline (the "Embedding Model" box in both the
offline ingestion path and the online query path).

Two implementations share one tiny interface:

* FastEmbedEmbedder  - a real sentence-embedding model (BAAI/bge-small-en-v1.5
  by default) run in-process via ONNX. ~100 MB, no PyTorch, no API key.
  Downloaded from Hugging Face on first use, then cached.
* HashingEmbedder    - a deterministic hashed bag-of-words fallback. No download,
  no network. Used by unit tests and as an offline fallback. It is NOT
  semantic: it only matches shared words, so don't use it to judge quality.

Select with RAG_EMBEDDER=fastembed|hashing (default: fastembed) and
RAG_EMBED_MODEL=<fastembed model name>.
"""
from __future__ import annotations

import hashlib
import os
import re
from typing import Protocol

import numpy as np

DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"


class Embedder(Protocol):
    name: str

    def embed_documents(self, texts: list[str]) -> np.ndarray: ...
    def embed_query(self, text: str) -> np.ndarray: ...


def _l2_normalize(matrix: np.ndarray) -> np.ndarray:
    matrix = np.asarray(matrix, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


class FastEmbedEmbedder:
    def __init__(self, model_name: str = DEFAULT_MODEL):
        self.model_name = model_name
        self.name = f"fastembed:{model_name}"
        self._model = None

    def _load(self):
        if self._model is None:
            from fastembed import TextEmbedding
            self._model = TextEmbedding(self.model_name)
        return self._model

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        vectors = list(self._load().embed(texts))
        return _l2_normalize(np.vstack(vectors))

    def embed_query(self, text: str) -> np.ndarray:
        vectors = list(self._load().query_embed(text))
        return _l2_normalize(np.vstack(vectors))[0]


class HashingEmbedder:
    """Deterministic hashed bag-of-words vectors (lexical, not semantic)."""

    _TOKEN = re.compile(r"[a-z0-9]+")

    def __init__(self, dim: int = 512):
        self.dim = dim
        self.name = f"hashing-bow:{dim}"

    def _vector(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        for token in self._TOKEN.findall(text.lower()):
            if len(token) > 3 and token.endswith("s"):
                token = token[:-1]
            digest = hashlib.md5(token.encode("utf-8")).digest()
            slot = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[slot] += sign
        return vec

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return _l2_normalize(np.vstack([self._vector(t) for t in texts]))

    def embed_query(self, text: str) -> np.ndarray:
        return _l2_normalize(self._vector(text)[None, :])[0]


_CACHE: dict[str, Embedder] = {}


def get_embedder(kind: str | None = None) -> Embedder:
    """Returns a cached embedder so Streamlit reruns don't reload the model."""
    kind = (kind or os.getenv("RAG_EMBEDDER", "fastembed")).lower().strip()
    if kind == "hashing":
        key = "hashing"
        if key not in _CACHE:
            _CACHE[key] = HashingEmbedder()
    elif kind == "fastembed":
        model = os.getenv("RAG_EMBED_MODEL", DEFAULT_MODEL)
        key = f"fastembed:{model}"
        if key not in _CACHE:
            _CACHE[key] = FastEmbedEmbedder(model)
    else:
        raise ValueError(f"Unknown embedder '{kind}'. Use 'fastembed' or 'hashing'.")
    return _CACHE[key]
