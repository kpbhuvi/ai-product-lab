import streamlit as st

st.set_page_config(page_title="AI Product Lab — Bhuvaneswari KP", page_icon="🧪", layout="wide")

st.title("🧪 AI Product Lab")
st.write(
    "Three working AI tools I built to show, not just tell — the three artifacts "
    "an AI PM produces most: requirements, backlog, and grounded answers over "
    "internal knowledge. Pick one from the sidebar, or the cards below."
)
st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("### 📝 PRD Generator")
    st.write(
        "Turns a feature idea and research notes into a full PRD, then critiques "
        "and scores its own draft like a skeptical Head of Product."
    )
    st.page_link("pages/1_PRD_Generator.py", label="Open PRD Generator →", use_container_width=True)

with col2:
    st.markdown("### 🎫 Jira Story Generator")
    st.write(
        "Breaks a feature into INVEST-compliant user stories with acceptance "
        "criteria, story points, and priority — exports as a Jira-ready CSV."
    )
    st.page_link("pages/2_Jira_Story_Generator.py", label="Open Story Generator →", use_container_width=True)

with col3:
    st.markdown("### 📚 RAG Knowledge Assistant")
    st.write(
        "Upload documents and ask questions. Answers are grounded strictly in "
        "the docs, with citations back to the source chunk (semantic embeddings or TF-IDF retrieval)."
    )
    st.page_link("pages/3_RAG_Knowledge_Assistant.py", label="Open RAG Assistant →", use_container_width=True)

st.divider()
st.caption(
    "Part of the AI Product Manager portfolio at "
    "[aiwithbhuvi.blog](https://www.aiwithbhuvi.blog) · "
    "[kpbhuvi@gmail.com](mailto:kpbhuvi@gmail.com)"
)
