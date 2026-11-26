from pathlib import Path

import streamlit as st

from common.ui import render_provider_banner, run_with_error_handling
from logic.rag_assistant import build_index, answer_question

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_docs"
SAMPLE_SUFFIXES = {".md", ".txt", ".html", ".pdf", ".docx"}
EXAMPLE_QUESTIONS = [
    "How long do I have to get my money back on a yearly subscription?",
    "Does Lumen use our content to train its AI?",
    "What compensation do we get if uptime drops below the guarantee?",
    "What is Lumen's parental leave policy?",
]

st.set_page_config(page_title="RAG Knowledge Assistant — AI Lab", page_icon="📚", layout="wide")

st.markdown("[← Back to AI Lab](/)")
st.title("📚 Enterprise RAG Knowledge Assistant")
st.write(
    "Upload PRDs, release notes, or policy docs (.txt, .md, .html, .pdf, .docx) and ask questions. "
    "Answers are grounded strictly in the uploaded documents, with citations back to the "
    "source chunk. Retrieval runs locally (semantic embeddings or TF-IDF); generation uses "
    "your configured LLM."
)
render_provider_banner()

with st.expander("How the pipeline works"):
    st.markdown(
        "**Offline ingestion:** load & extract text → split into overlapping chunks → "
        "embed each chunk → store vectors in the vector store.\n\n"
        "**Online query:** embed the question → top-k nearest-neighbour search (cosine similarity) → "
        "augment the prompt with the retrieved chunks → LLM writes a cited answer."
    )
st.divider()

# ---- Ingestion settings ----------------------------------------------------
c1, c2, c3 = st.columns(3)
retriever_label = c1.selectbox(
    "Retriever", ["Embeddings (semantic)", "TF-IDF (keyword)"],
    help="Embeddings match meaning ('money back' ≈ 'refund'). TF-IDF matches shared words only. "
         "The embedding model (~100 MB) downloads on first use.",
)
chunk_size = c2.slider("Chunk size (words)", 60, 400, 120, step=20)
overlap = c3.slider("Chunk overlap (words)", 0, 100, 30, step=10)
retriever = "embedding" if retriever_label.startswith("Embeddings") else "tfidf"

uploaded_files = st.file_uploader(
    "Upload one or more documents", type=["txt", "md", "html", "pdf", "docx"],
    accept_multiple_files=True,
)

files: dict[str, bytes] = {}
use_samples = False
if uploaded_files:
    files = {f.name: f.getvalue() for f in uploaded_files}
elif SAMPLE_DIR.exists():
    st.caption("No files uploaded? Try the built-in demo knowledge base (fictional company 'Lumen Workspace').")
    use_samples = st.toggle("Use sample documents", value=False)
    if use_samples:
        files = {p.name: p.read_bytes() for p in sorted(SAMPLE_DIR.iterdir())
                 if p.suffix.lower() in SAMPLE_SUFFIXES}

if files:
    if st.button("Build knowledge index", type="primary"):
        with st.spinner("Extracting, chunking and embedding documents..."):
            index = run_with_error_handling(
                build_index, files, retriever=retriever, chunk_size=chunk_size, overlap=overlap
            )
        if index:
            st.session_state["rag_index"] = index
            st.session_state["rag_doc_names"] = list(files.keys())
            info = index.describe()
            st.success(
                f"Indexed {len(files)} document(s) into {info['chunks']} chunks "
                f"using {info['model']} ({info['dimensions']} dimensions)."
            )


def _use_example(question: str) -> None:
    st.session_state["rag_query"] = question


if "rag_index" in st.session_state:
    st.caption("Indexed: " + ", ".join(st.session_state["rag_doc_names"]))
    st.divider()

    if use_samples:
        st.caption("Try an example:")
        cols = st.columns(len(EXAMPLE_QUESTIONS))
        for col, q in zip(cols, EXAMPLE_QUESTIONS):
            col.button(q, on_click=_use_example, args=(q,), use_container_width=True)

    query = st.text_input("Ask a question about your documents", key="rag_query",
                          placeholder="e.g. What's our refund policy for annual plans?")
    if st.button("Ask", type="primary") and query.strip():
        with st.spinner("Retrieving relevant sections and drafting an answer..."):
            result = run_with_error_handling(answer_question, query, st.session_state["rag_index"])
        if result:
            st.markdown("### Answer")
            st.write(result["answer"])

            if result["sources"]:
                st.markdown("### Sources")
                for n, r in enumerate(result["sources"], start=1):
                    with st.expander(f"[{n}] {r.chunk.doc_name} · chunk {r.chunk.index} · relevance {r.score:.2f}"):
                        st.write(r.chunk.text)

                with st.expander("Augmented prompt sent to the LLM"):
                    st.code(result["prompt"], language="text")
else:
    st.info("Upload (or toggle the sample documents) and build the index to start asking questions.")
