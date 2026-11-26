"""Tests for the embedding/vector-store half of the RAG pipeline.

All offline: the HashingEmbedder stands in for the real sentence-embedding model,
so no model download or network call is needed.
"""
from pathlib import Path

import numpy as np
import pytest

from logic.embeddings import HashingEmbedder, get_embedder
from logic.rag_assistant import (
    Chunk, EmbeddingIndex, TfidfIndex, answer_question, build_index, extract_text,
)
from logic.rag_eval import evaluate, load_questions
from logic.vector_store import VectorStore

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_docs"
SAMPLE_FILES = {p.name: p.read_bytes() for p in sorted(SAMPLE_DIR.iterdir())
                if p.suffix in {".md", ".txt", ".html", ".pdf", ".docx"}}


def test_extract_text_html_strips_tags_and_scripts():
    html = (b"<html><head><style>p{color:red}</style><script>var secret=1;</script></head>"
            b"<body><h1>Title</h1><p>Hello <b>world</b></p></body></html>")
    text = extract_text(html, "page.html")
    assert "Hello" in text and "world" in text and "Title" in text
    assert "secret" not in text and "color:red" not in text and "<" not in text


def test_hashing_embedder_is_deterministic_and_normalised():
    emb = HashingEmbedder()
    a = emb.embed_documents(["refund policy"])
    b = emb.embed_documents(["refund policy"])
    assert np.allclose(a, b)
    assert pytest.approx(float(np.linalg.norm(a[0])), rel=1e-5) == 1.0


def test_get_embedder_rejects_unknown_kind():
    with pytest.raises(ValueError):
        get_embedder("nonsense")


def test_vector_store_search_and_roundtrip(tmp_path):
    store = VectorStore()
    store.add(np.array([[1, 0], [0, 1]], dtype=np.float32), [{"id": "x"}, {"id": "y"}])
    top = store.search(np.array([0.9, 0.1], dtype=np.float32), top_k=1)
    assert top[0][0] == 0

    store.save(tmp_path)
    loaded = VectorStore.load(tmp_path)
    assert len(loaded) == 2 and loaded.metadata[1]["id"] == "y"
    assert loaded.search(np.array([0.0, 1.0], dtype=np.float32), top_k=1)[0][0] == 1


def test_vector_store_rejects_mismatched_input():
    store = VectorStore()
    with pytest.raises(ValueError):
        store.add(np.zeros((2, 3), dtype=np.float32), [{"a": 1}])


def test_embedding_index_finds_relevant_chunk():
    chunks = [
        Chunk("policy.txt", 0, "Refunds are processed within 5 business days of the request."),
        Chunk("notes.txt", 0, "Version 2.1 adds dark mode and fixes login bugs on Safari."),
    ]
    index = EmbeddingIndex(chunks, embedder=HashingEmbedder())
    results = index.search("how do refunds work", top_k=1)
    assert results[0].chunk.doc_name == "policy.txt"
    assert index.describe()["retriever"] == "embedding"


def test_embedding_index_save_and_load_without_reembedding(tmp_path):
    chunks = [Chunk("a.txt", 0, "alpha beta gamma"), Chunk("b.txt", 0, "delta epsilon zeta")]
    index = EmbeddingIndex(chunks, embedder=HashingEmbedder())
    index.save(tmp_path)
    loaded = EmbeddingIndex.load(tmp_path, embedder=HashingEmbedder())
    assert [c.text for c in loaded.chunks] == [c.text for c in chunks]
    assert loaded.search("delta", top_k=1)[0].chunk.doc_name == "b.txt"


def test_build_index_selects_retriever():
    files = {"a.txt": b"refunds take five business days", "b.txt": b"dark mode was added"}
    assert isinstance(build_index(files), TfidfIndex)
    assert isinstance(build_index(files, retriever="embedding", embedder=HashingEmbedder()),
                      EmbeddingIndex)
    with pytest.raises(ValueError):
        build_index(files, retriever="bm25")


def test_answer_question_returns_prompt_with_retrieved_context():
    index = build_index({"policy.txt": b"Refunds are processed within 5 business days."},
                        retriever="embedding", embedder=HashingEmbedder())
    result = answer_question("How long do refunds take?", index,
                             llm_fn=lambda system, user: "5 business days [1]")
    assert "Refunds are processed" in result["prompt"]
    assert result["sources"]


def test_sample_docs_cover_every_supported_format():
    assert {Path(n).suffix for n in SAMPLE_FILES} == {".md", ".txt", ".html", ".pdf", ".docx"}
    for name, raw in SAMPLE_FILES.items():
        assert len(extract_text(raw, name).split()) > 100, name


def test_every_eval_fact_exists_in_its_source_document():
    """Guards the golden set: an eval question must be answerable from the sample docs."""
    for q in load_questions(SAMPLE_DIR / "eval_questions.json"):
        if not q["expected_doc"]:
            continue
        text = " ".join(extract_text(SAMPLE_FILES[q["expected_doc"]], q["expected_doc"]).split()).lower()
        assert q["expected_fact"].lower() in text, q["question"]


def test_tfidf_baseline_retrieval_quality_does_not_regress():
    index = build_index(SAMPLE_FILES, retriever="tfidf", chunk_size=120, overlap=30)
    report = evaluate(index, load_questions(SAMPLE_DIR / "eval_questions.json"))
    assert report["answerable"] == 14 and report["unanswerable"] == 1
    assert report["hit@3"] >= 0.80
