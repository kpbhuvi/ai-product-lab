import pytest

from logic.rag_assistant import (
    chunk_text, build_index, answer_question, extract_text, TfidfIndex, Chunk
)


def test_extract_text_plain_txt():
    text = extract_text(b"hello world", "notes.txt")
    assert text == "hello world"


def test_extract_text_rejects_unsupported():
    with pytest.raises(ValueError):
        extract_text(b"data", "image.png")


def test_chunk_text_splits_long_documents():
    long_text = " ".join(f"word{i}" for i in range(2000))
    chunks = chunk_text(long_text, doc_name="doc.txt", chunk_size=500, overlap=50)
    assert len(chunks) > 1
    assert all(c.doc_name == "doc.txt" for c in chunks)


def test_chunk_text_empty_returns_no_chunks():
    assert chunk_text("   ", doc_name="empty.txt") == []


def test_build_index_and_search_finds_relevant_chunk():
    files = {
        "release_notes.txt": b"Version 2.1 adds dark mode and fixes login bugs on Safari.",
        "policy.txt": b"Refunds are processed within 5 business days of the return request.",
    }
    index = build_index(files)
    results = index.search("How do refunds work?", top_k=2)
    assert results
    assert "refund" in results[0].chunk.text.lower()


def test_answer_question_grounds_answer_in_retrieved_chunks():
    chunks = [
        Chunk(doc_name="policy.txt", index=0, text="Refunds are processed within 5 business days."),
        Chunk(doc_name="release_notes.txt", index=0, text="Version 2.1 adds dark mode."),
    ]
    index = TfidfIndex(chunks)

    captured = {}
    def fake_llm(system_prompt, user_prompt):
        captured["user_prompt"] = user_prompt
        return "Refunds take 5 business days [1]."

    result = answer_question("How long do refunds take?", index, llm_fn=fake_llm)
    assert "5 business days" in result["answer"]
    assert result["sources"]
    assert "Refunds are processed" in captured["user_prompt"]


def test_answer_question_requires_query():
    chunks = [Chunk(doc_name="a.txt", index=0, text="some content here")]
    index = TfidfIndex(chunks)
    with pytest.raises(ValueError):
        answer_question("", index, llm_fn=lambda s, u: "x")
