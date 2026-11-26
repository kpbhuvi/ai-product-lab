"""
Enterprise RAG Knowledge Assistant — core logic.

Pipeline (mirrors the standard RAG architecture):

  Offline ingestion:  load/extract (.txt .md .html .pdf .docx) -> chunk ->
                      embed -> store vectors in the vector store
  Online query:       embed query -> top-k vector search -> augment prompt with
                      retrieved chunks -> LLM answer with citations

Two interchangeable retrievers share the same `.search()` interface:
  * "embedding" - semantic search (sentence-embedding model + vector store)
  * "tfidf"     - lexical TF-IDF cosine similarity (no model, no download)

Retrieval is fully offline/testable; only the final answer synthesis step
calls the LLM.
"""
from __future__ import annotations

import io
import json
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable, Optional, Union

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from common.llm import chat_completion
from logic.embeddings import Embedder, get_embedder
from logic.vector_store import VectorStore

LLMFn = Callable[[str, str], str]

ANSWER_SYSTEM_PROMPT = """You are an enterprise knowledge assistant. Answer \
ONLY using the provided source excerpts. If the excerpts don't contain the \
answer, say so plainly instead of guessing. Always cite which excerpt \
number(s) support each claim, like [1] or [2, 3]."""


@dataclass
class Chunk:
    doc_name: str
    index: int
    text: str


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float


class _HTMLTextExtractor(HTMLParser):
    _SKIP = {"script", "style", "noscript"}
    _BLOCK = {"p", "div", "br", "li", "tr", "section", "article", "table",
              "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self._SKIP:
            self._skip_depth += 1
        elif tag in self._BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self._SKIP and self._skip_depth:
            self._skip_depth -= 1
        elif tag in self._BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip_depth:
            self.parts.append(data)


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Extracts plain text from an uploaded file based on its extension."""
    lower = filename.lower()
    if lower.endswith(".txt") or lower.endswith(".md"):
        return file_bytes.decode("utf-8", errors="ignore")

    if lower.endswith(".html") or lower.endswith(".htm"):
        extractor = _HTMLTextExtractor()
        extractor.feed(file_bytes.decode("utf-8", errors="ignore"))
        return "".join(extractor.parts)

    if lower.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if lower.endswith(".docx"):
        import docx
        document = docx.Document(io.BytesIO(file_bytes))
        return "\n".join(p.text for p in document.paragraphs)

    raise ValueError(f"Unsupported file type: {filename}. Use .txt, .md, .html, .pdf, or .docx")


def chunk_text(text: str, doc_name: str, chunk_size: int = 800, overlap: int = 150) -> list[Chunk]:
    """Splits text into overlapping word-based chunks."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    words = text.split(" ")
    chunks: list[Chunk] = []
    step = max(chunk_size - overlap, 1)
    idx = 0
    for start in range(0, len(words), step):
        window = words[start:start + chunk_size]
        if not window:
            continue
        chunks.append(Chunk(doc_name=doc_name, index=idx, text=" ".join(window)))
        idx += 1
        if start + chunk_size >= len(words):
            break
    return chunks


class TfidfIndex:
    """A tiny in-memory TF-IDF search index over a list of Chunks."""

    def __init__(self, chunks: list[Chunk]):
        if not chunks:
            raise ValueError("Cannot build an index over zero chunks")
        self.chunks = chunks
        self.vectorizer = TfidfVectorizer(stop_words="english", max_features=20000)
        self.matrix = self.vectorizer.fit_transform([c.text for c in chunks])

    def describe(self) -> dict:
        return {"retriever": "tfidf", "model": "TF-IDF (scikit-learn)",
                "chunks": len(self.chunks), "dimensions": self.matrix.shape[1]}

    def search(self, query: str, top_k: int = 4) -> list[RetrievedChunk]:
        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.matrix)[0]
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        results = [
            RetrievedChunk(chunk=self.chunks[i], score=float(scores[i]))
            for i in ranked[:top_k] if scores[i] > 0
        ]
        return results


class EmbeddingIndex:
    """Semantic index: chunks are embedded once (offline step) and stored in a
    VectorStore; each query is embedded and matched by cosine similarity."""

    def __init__(self, chunks: list[Chunk], embedder: Optional[Embedder] = None,
                 store: Optional[VectorStore] = None):
        if not chunks:
            raise ValueError("Cannot build an index over zero chunks")
        self.chunks = chunks
        self.embedder = embedder or get_embedder()
        if store is None:
            store = VectorStore()
            vectors = self.embedder.embed_documents([c.text for c in chunks])
            store.add(vectors, [{"doc_name": c.doc_name, "index": c.index} for c in chunks])
        self.store = store

    def describe(self) -> dict:
        return {"retriever": "embedding", "model": self.embedder.name,
                "chunks": len(self.chunks), "dimensions": self.store.dim}

    def search(self, query: str, top_k: int = 4) -> list[RetrievedChunk]:
        query_vec = self.embedder.embed_query(query)
        return [RetrievedChunk(chunk=self.chunks[i], score=score)
                for i, score in self.store.search(query_vec, top_k=top_k)]

    def save(self, directory: Union[str, Path]) -> None:
        """Persists vectors + chunk text so the index can be reloaded without re-embedding."""
        directory = Path(directory)
        self.store.save(directory)
        (directory / "chunks.json").write_text(
            json.dumps([{"doc_name": c.doc_name, "index": c.index, "text": c.text}
                        for c in self.chunks]), encoding="utf-8")
        (directory / "embedder.txt").write_text(self.embedder.name, encoding="utf-8")

    @classmethod
    def load(cls, directory: Union[str, Path], embedder: Optional[Embedder] = None) -> "EmbeddingIndex":
        directory = Path(directory)
        raw = json.loads((directory / "chunks.json").read_text(encoding="utf-8"))
        chunks = [Chunk(doc_name=c["doc_name"], index=c["index"], text=c["text"]) for c in raw]
        return cls(chunks, embedder=embedder, store=VectorStore.load(directory))


Index = Union[TfidfIndex, EmbeddingIndex]


def build_index(files: dict[str, bytes], retriever: str = "tfidf",
                embedder: Optional[Embedder] = None,
                chunk_size: int = 800, overlap: int = 150) -> Index:
    """files: mapping of filename -> raw bytes.
    retriever: "tfidf" (default, no model needed) or "embedding" (semantic).
    Returns a searchable index."""
    if retriever not in ("tfidf", "embedding"):
        raise ValueError("retriever must be 'tfidf' or 'embedding'")

    all_chunks: list[Chunk] = []
    for filename, raw_bytes in files.items():
        text = extract_text(raw_bytes, filename)
        all_chunks.extend(chunk_text(text, doc_name=filename,
                                     chunk_size=chunk_size, overlap=overlap))
    if retriever == "embedding":
        return EmbeddingIndex(all_chunks, embedder=embedder)
    return TfidfIndex(all_chunks)


def _format_context(results: list[RetrievedChunk]) -> str:
    lines = []
    for n, r in enumerate(results, start=1):
        lines.append(f"[{n}] (source: {r.chunk.doc_name}, chunk {r.chunk.index})\n{r.chunk.text}")
    return "\n\n".join(lines)


def answer_question(query: str, index: Index, top_k: int = 4,
                     llm_fn: Optional[LLMFn] = None) -> dict:
    """Retrieves relevant chunks and asks the LLM to answer grounded in them.
    Returns {"answer": str, "sources": [RetrievedChunk, ...], "prompt": str}"""
    if not query.strip():
        raise ValueError("query is required")

    llm_fn = llm_fn or chat_completion
    results = index.search(query, top_k=top_k)

    if not results:
        return {
            "answer": "I couldn't find anything relevant to that question in the uploaded documents.",
            "sources": [],
            "prompt": "",
        }

    context = _format_context(results)
    user_prompt = (
        f"Source excerpts:\n{context}\n\n"
        f"Question: {query}\n\n"
        "Answer the question using only the excerpts above, with inline citations like [1]."
    )
    answer = llm_fn(ANSWER_SYSTEM_PROMPT, user_prompt).strip()
    return {"answer": answer, "sources": results, "prompt": user_prompt}
