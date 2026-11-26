"""
A small persistent vector store (the "Vector Database" box in the diagram).

Vectors are L2-normalised, so cosine similarity is a plain dot product and
nearest-neighbour search is exact (brute force). That is plenty for a few
thousand chunks and keeps the dependency list short. The interface
(add / search / save / load) mirrors what you would call on Chroma, Pinecone
or Weaviate, so swapping in a managed vector DB later only touches this file.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np


class VectorStore:
    def __init__(self) -> None:
        self.vectors = np.zeros((0, 0), dtype=np.float32)
        self.metadata: list[dict] = []

    def __len__(self) -> int:
        return len(self.metadata)

    def add(self, vectors: np.ndarray, metadata: list[dict]) -> None:
        vectors = np.asarray(vectors, dtype=np.float32)
        if vectors.ndim != 2 or len(vectors) != len(metadata):
            raise ValueError("vectors must be 2-D with one metadata dict per row")
        if len(self.metadata) == 0:
            self.vectors = vectors
        else:
            if vectors.shape[1] != self.vectors.shape[1]:
                raise ValueError("embedding dimension mismatch")
            self.vectors = np.vstack([self.vectors, vectors])
        self.metadata.extend(metadata)

    @property
    def dim(self) -> int:
        return int(self.vectors.shape[1]) if len(self) else 0

    def search(self, query_vector: np.ndarray, top_k: int = 4) -> list[tuple[int, float]]:
        """Returns [(row_index, cosine_score), ...] best first."""
        if len(self) == 0:
            return []
        scores = self.vectors @ np.asarray(query_vector, dtype=np.float32)
        top_k = min(top_k, len(scores))
        order = np.argsort(-scores)[:top_k]
        return [(int(i), float(scores[i])) for i in order]

    def save(self, directory: str | Path) -> None:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        np.save(directory / "vectors.npy", self.vectors)
        (directory / "metadata.json").write_text(json.dumps(self.metadata), encoding="utf-8")

    @classmethod
    def load(cls, directory: str | Path) -> "VectorStore":
        directory = Path(directory)
        store = cls()
        store.vectors = np.load(directory / "vectors.npy")
        store.metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
        return store
