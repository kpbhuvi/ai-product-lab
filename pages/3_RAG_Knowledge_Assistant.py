import streamlit as st

from common.ui import render_provider_banner, run_with_error_handling
from logic.rag_assistant import build_index, answer_question

st.set_page_config(page_title="RAG Knowledge Assistant — AI Lab", page_icon="📚", layout="wide")

st.markdown("[← Back to AI Lab](/)")
st.title("📚 Enterprise RAG Knowledge Assistant")
st.write(
    "Upload PRDs, release notes, or policy docs (.txt, .md, .pdf, .docx) and ask questions. "
    "Answers are grounded strictly in the uploaded documents, with citations back to the "
    "source chunk — retrieval runs locally via TF-IDF, generation uses your configured LLM."
)
render_provider_banner()
st.divider()

uploaded_files = st.file_uploader(
    "Upload one or more documents", type=["txt", "md", "pdf", "docx"], accept_multiple_files=True
)

if uploaded_files:
    files = {f.name: f.getvalue() for f in uploaded_files}
    if st.button("Build knowledge index", type="primary"):
        with st.spinner("Chunking and indexing documents..."):
            index = run_with_error_handling(build_index, files)
        if index:
            st.session_state["rag_index"] = index
            st.session_state["rag_doc_names"] = list(files.keys())
            st.success(f"Indexed {len(files)} document(s) into {len(index.chunks)} chunks.")

if "rag_index" in st.session_state:
    st.caption("Indexed: " + ", ".join(st.session_state["rag_doc_names"]))
    st.divider()

    query = st.text_input("Ask a question about your documents",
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
else:
    st.info("Upload and index at least one document to start asking questions.")
