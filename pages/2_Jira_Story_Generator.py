import pandas as pd
import streamlit as st

from common.ui import render_provider_banner, run_with_error_handling
from logic.jira_story_generator import generate_stories, to_jira_csv

st.set_page_config(page_title="Jira Story Generator — AI Lab", page_icon="🎫", layout="wide")

st.markdown("[← Back to AI Lab](/)")
st.title("🎫 AI Jira Story Generator")
st.write(
    "Describe a feature and the tool breaks it into INVEST-compliant user stories with "
    "acceptance criteria, story points, and priority — ready to export as a Jira-importable CSV."
)
render_provider_banner()
st.divider()

with st.form("story_form"):
    feature_description = st.text_area("Feature description *", height=120,
                                        placeholder="e.g. Add low-stock reorder alerts: threshold setting, email notification, and a dashboard widget.")
    col1, col2 = st.columns(2)
    with col1:
        num_stories = st.slider("Number of stories", min_value=1, max_value=12, value=5)
    with col2:
        epic_name = st.text_input("Epic name (optional)", placeholder="e.g. Inventory Alerts")
    submitted = st.form_submit_button("Generate stories", type="primary", use_container_width=True)

if submitted:
    if not feature_description.strip():
        st.error("Feature description is required.")
    else:
        with st.spinner("Breaking feature into stories..."):
            stories = run_with_error_handling(
                generate_stories, feature_description, num_stories, epic_name
            )
        if stories:
            st.session_state["stories"] = stories

if "stories" in st.session_state:
    stories = st.session_state["stories"]
    st.divider()
    st.subheader(f"{len(stories)} stories generated")

    df = pd.DataFrame([{
        "Summary": s.summary,
        "Points": s.story_points,
        "Priority": s.priority,
        "Epic": s.epic_name,
    } for s in stories])
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.download_button("⬇ Download Jira CSV", to_jira_csv(stories),
                        file_name="jira_stories.csv", mime="text/csv", type="primary")

    st.divider()
    for i, s in enumerate(stories, start=1):
        with st.expander(f"{i}. {s.summary}  ·  {s.story_points} pts  ·  {s.priority}"):
            st.markdown(f"**Description**\n\n{s.description}")
            st.markdown("**Acceptance criteria**")
            for ac in s.acceptance_criteria:
                st.markdown(f"- {ac}")
