"""Compare retrievers on the golden question set.

Usage (from the ai_lab folder):
    python scripts/run_rag_eval.py                       # tfidf vs embedding (downloads the model on first run)
    python scripts/run_rag_eval.py --embedder hashing    # fully offline smoke test
    python scripts/run_rag_eval.py --chunk-size 120 --overlap 30 --verbose
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from logic.embeddings import get_embedder          # noqa: E402
from logic.rag_assistant import build_index        # noqa: E402
from logic.rag_eval import evaluate, load_questions  # noqa: E402

SAMPLE_DIR = ROOT / "sample_docs"
DOC_SUFFIXES = {".md", ".txt", ".html", ".pdf", ".docx"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunk-size", type=int, default=120)
    ap.add_argument("--overlap", type=int, default=30)
    ap.add_argument("--embedder", default=None, help="fastembed (default) or hashing")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    files = {p.name: p.read_bytes() for p in sorted(SAMPLE_DIR.iterdir())
             if p.suffix.lower() in DOC_SUFFIXES}
    questions = load_questions(SAMPLE_DIR / "eval_questions.json")
    embedder = get_embedder(args.embedder)

    print(f"{len(files)} docs | chunk_size={args.chunk_size} overlap={args.overlap}\n")
    print(f"{'retriever':<44}{'chunks':>7}{'hit@1':>8}{'hit@3':>8}{'MRR':>8}")
    for retriever in ("tfidf", "embedding"):
        index = build_index(files, retriever=retriever, embedder=embedder,
                            chunk_size=args.chunk_size, overlap=args.overlap)
        info = index.describe()
        report = evaluate(index, questions)
        label = f"{retriever} ({info['model']})"
        print(f"{label:<44}{info['chunks']:>7}{report['hit@1']:>8.2f}{report['hit@3']:>8.2f}{report['mrr']:>8.2f}")
        if args.verbose:
            for row in report["per_question"]:
                print(f"    rank={row['rank']!s:<5} {row['question']}")
    print(f"\n(+{report['unanswerable']} unanswerable probe(s) excluded from retrieval metrics)")


if __name__ == "__main__":
    main()
