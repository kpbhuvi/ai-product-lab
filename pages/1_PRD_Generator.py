import streamlit as st

from common.ui import render_provider_banner, run_with_error_handling
from logic.prd_generator import generate_prd, critique_prd

st.set_page_config(page_title="PRD Generator — AI Lab", page_icon="📝", layout="wide")

st.markdown("[← Back to AI Lab](/)")
st.title("📝 AI Product Requirements Generator")
st.write(
    "Describe a feature idea and any research notes you have. The tool drafts a full "
    "PRD, then runs a second pass critiquing and scoring its own draft — the way a "
    "skeptical Head of Product would before it goes to engineering."
)
render_provider_banner()
st.divider()

with st.form("prd_form"):
    feature_idea = st.text_area("Feature idea *", height=100,
                                 placeholder="e.g. Let customers set a low-stock reorder threshold that triggers an automatic email alert.")
    col1, col2 = st.columns(2)
    with col1:
        research_notes = st.text_area("Research / discovery notes (optional)", height=140,
                                       placeholder="Interview quotes, funnel data, support ticket themes...")
        audience = st.text_input("Target audience (optional)", placeholder="e.g. SMB shop owners on the Pro plan")
    with col2:
        constraints = st.text_area("Known constraints (optional)", height=140,
                                    placeholder="Timeline, budget, compliance, technical limits...")
    submitted = st.form_submit_button("Generate PRD", type="primary", use_container_width=True)

if submitted:
    if not feature_idea.strip():
        st.error("Feature idea is required.")
    else:
        with st.spinner("Drafting PRD..."):
            prd = run_with_error_handling(
                generate_prd, feature_idea, research_notes, audience, constraints
            )
        if prd:
            st.session_state["prd_markdown"] = prd
            st.session_state.pop("prd_critique", None)

if "prd_markdown" in st.session_state:
    st.divider()
    st.subheader("Draft PRD")
    st.markdown(st.session_state["prd_markdown"])
    st.download_button("Download as Markdown", st.session_state["prd_markdown"],
                        file_name="prd_draft.md", mime="text/markdown")

    if st.button("🔍 Critique this draft"):
        with st.spinner("Reviewing draft like a skeptical Head of Product..."):
            critique = run_with_error_handling(critique_prd, st.session_state["prd_markdown"])
        if critique:
            st.session_state["prd_critique"] = critique

    if "prd_critique" in st.session_state:
        c = st.session_state["prd_critique"]
        st.subheader(f"Critique — Score: {c['score']}/10")
        st.write(c["summary"])
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Gaps & risks**")
            for issue in c["issues"]:
                st.markdown(f"- {issue}")
        with col2:
            st.markdown("**Strengths**")
            for strength in c["strengths"]:
                st.markdown(f"- {strength}")
