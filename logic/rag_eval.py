"""
Retrieval evaluation for the RAG pipeline.

For each golden question we check whether the *answer-bearing chunk* shows up
in the top-k results: a hit means a retrieved chunk comes from the expected
document AND its text contains the expected fact string. That is stricter than
"right document" - it proves the right passage was retrieved.

Questions with expected_doc == null are "unanswerable" probes. They are
excluded from retrieval metrics and reported separately, because the correct
behaviour there is for the LLM to say the documents don't cover it.

Metrics: hit@k (share of answerable questions answered within the top k) and
MRR (mean reciprocal rank of the first answer-bearing chunk).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Union


def load_questions(path: Union[str, Path]) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _is_hit(retrieved, expected_doc: str, expected_fact: str) -> bool:
    return (retrieved.chunk.doc_name == expected_doc
            and _norm(expected_fact) in _norm(retrieved.chunk.text))


def evaluate(index, questions: list[dict], ks: tuple[int, ...] = (1, 3), max_k: int = 5) -> dict:
    answerable = [q for q in questions if q.get("expected_doc")]
    per_question = []
    reciprocal_ranks = []
    hits = {k: 0 for k in ks}

    for q in answerable:
        results = index.search(q["question"], top_k=max_k)
        rank = next((i for i, r in enumerate(results, start=1)
                     if _is_hit(r, q["expected_doc"], q["expected_fact"])), None)
        reciprocal_ranks.append(1.0 / rank if rank else 0.0)
        for k in ks:
            if rank is not None and rank <= k:
                hits[k] += 1
        per_question.append({"question": q["question"], "rank": rank,
                             "top_doc": results[0].chunk.doc_name if results else None})

    n = len(answerable) or 1
    return {
        "answerable": len(answerable),
        "unanswerable": len(questions) - len(answerable),
        **{f"hit@{k}": hits[k] / n for k in ks},
        "mrr": sum(reciprocal_ranks) / n,
        "per_question": per_question,
    }
