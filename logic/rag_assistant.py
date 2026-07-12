"""
Enterprise RAG Knowledge Assistant — core logic.

Lets a user upload PRDs, release notes, or policy docs (.txt/.md/.pdf/.docx),
chunks them, retrieves the most relevant chunks for a question using TF-IDF
cosine similarity (fast, deterministic, and needs no API key), then asks the
LLM to answer strictly from those chunks with citations back to source
chunks. Retrieval logic is fully offline/testable; only the final answer
synthesis step calls the LLM.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Callable, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from common.llm import chat_completion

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


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Extracts plain text from an uploaded file based on its extension."""
    lower = filename.lower()
    if lower.endswith(".txt") or lower.endswith(".md"):
        return file_bytes.decode("utf-8", errors="ignore")

    if lower.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if lower.endswith(".docx"):
        import docx
        document = docx.Document(io.BytesIO(file_bytes))
        return "\n".join(p.text for p in document.paragraphs)

    raise ValueError(f"Unsupported file type: {filename}. Use .txt, .md, .pdf, or .docx")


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

    def search(self, query: str, top_k: int = 4) -> list[RetrievedChunk]:
        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.matrix)[0]
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        results = [
            RetrievedChunk(chunk=self.chunks[i], score=float(scores[i]))
            for i in ranked[:top_k] if scores[i] > 0
        ]
        return results


def build_index(files: dict[str, bytes]) -> TfidfIndex:
    """files: mapping of filename -> raw bytes. Returns a searchable TfidfIndex."""
    all_chunks: list[Chunk] = []
    for filename, raw_bytes in files.items():
        text = extract_text(raw_bytes, filename)
        all_chunks.extend(chunk_text(text, doc_name=filename))
    return TfidfIndex(all_chunks)


def _format_context(results: list[RetrievedChunk]) -> str:
    lines = []
    for n, r in enumerate(results, start=1):
        lines.append(f"[{n}] (source: {r.chunk.doc_name}, chunk {r.chunk.index})\n{r.chunk.text}")
    return "\n\n".join(lines)


def answer_question(query: str, index: TfidfIndex, top_k: int = 4,
                     llm_fn: Optional[LLMFn] = None) -> dict:
    """Retrieves relevant chunks and asks the LLM to answer grounded in them.
    Returns {"answer": str, "sources": [RetrievedChunk, ...]}"""
    if not query.strip():
        raise ValueError("query is required")

    llm_fn = llm_fn or chat_completion
    results = index.search(query, top_k=top_k)

    if not results:
        return {
            "answer": "I couldn't find anything relevant to that question in the uploaded documents.",
            "sources": [],
        }

    context = _format_context(results)
    user_prompt = (
        f"Source excerpts:\n{context}\n\n"
        f"Question: {query}\n\n"
        "Answer the question using only the excerpts above, with inline citations like [1]."
    )
    answer = llm_fn(ANSWER_SYSTEM_PROMPT, user_prompt).strip()
    return {"answer": answer, "sources": results}
