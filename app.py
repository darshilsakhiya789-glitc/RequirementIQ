"""A simple, end-user interface for RequirementIQ."""
import json
import logging

import streamlit as st

from chains import generate_plan
from config import get_models, concurrency_limit
from report import markdown_report, section_blocks, escape_text

st.set_page_config(page_title="RequirementIQ", page_icon="📋", layout="wide",
                   initial_sidebar_state="collapsed")

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("RequirementIQ")
logger.setLevel(logging.INFO)

# Only presentation styles. The AI workflow stays in chains.py.
st.markdown("""
<style>
.block-container {
    max-width: 1020px;
    padding-top: 3rem;
    padding-bottom: 4rem;
}
div[data-testid="stForm"] {
    background: #ffffff;
    border: 1px solid #dbe5e7;
    border-radius: 16px;
    padding: 1.5rem;
}
div[data-testid="stFormSubmitButton"] button {
    min-height: 3rem;
    font-weight: 600;
    border-radius: 9px;
}
div[data-testid="stDownloadButton"] button {
    border-radius: 9px;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 12px;
}
h1, h2, h3 { letter-spacing: -0.025em; }
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {
    line-height: 1.65;
    overflow-wrap: anywhere;
}
[data-testid="stMarkdownContainer"] table {
    width: 100%;
}
[data-testid="stMarkdownContainer"] td {
    white-space: normal;
    overflow-wrap: anywhere;
}
</style>
""", unsafe_allow_html=True)


def project_form():
    with st.form("project_form"):
        idea = st.text_area(
            "Project idea",
            placeholder="Example: I want to build a food ordering app where customers can browse restaurants and place orders.",
            height=180,
            max_chars=12000,
            key="project_idea",
        )
        submitted = st.form_submit_button("Generate plan", type="primary",
                                          use_container_width=True)
    return idea, submitted


def friendly_error(error):
    # Log only safe diagnostics, never the exception's raw contents or a secret.
    message = str(error).lower()

    if "set gemini_api_key" in message:
        logger.warning("Missing GEMINI_API_KEY in .env.")
        return "The service is not set up yet. Please contact the application administrator."
    if "429" in message or "resource_exhausted" in message:
        logger.warning("AI service rate limit or quota reached (429).")
        return "The service has reached its usage limit. Please wait a moment and try again."
    if "503" in message or "unavailable" in message:
        logger.warning("AI service temporarily unavailable (503).")
        return "The service is temporarily unavailable. Please try again in a little while."
    if "401" in message or "403" in message or "api_key" in message or "api key" in message:
        logger.warning("AI service authorization failed. Check the .env configuration.")
        return "The service could not connect. Please contact the application administrator."
    if "404" in message or "not_found" in message:
        logger.warning("Configured model may be unavailable. Check GEMINI_MODEL in .env.")
        return "The service is not available right now. Please contact the application administrator."
    logger.warning("Generation failed: %s", type(error).__name__)
    return "We couldn't create the plan this time. Please try again."


if "plan" not in st.session_state:
    st.session_state.plan = None

st.title("RequirementIQ")

if st.session_state.plan is None:
    st.markdown("Describe your software idea to create a complete development plan.")
    idea, submitted = project_form()
else:
    with st.expander("Edit your project idea", expanded=False):
        idea, submitted = project_form()

if submitted:
    if not idea.strip():
        st.warning("Please describe your project first.")
    else:
        try:
            # No chain names, stages, model messages or debug details in the UI.
            with st.spinner("Creating your development plan…"):
                model, fallback = get_models()
                plan = generate_plan(
                    idea, model, fallback,
                    max_concurrency=concurrency_limit(),
                    progress=logger.info,
                )
        except Exception as error:
            st.error(friendly_error(error))
            if st.session_state.plan is not None:
                st.info("Your last successful plan is still available below.")
        else:
            st.session_state.plan = plan
            st.session_state.report_section = "Full plan"
            st.rerun()

plan = st.session_state.plan
if plan is not None:
    st.divider()
    st.header(escape_text(plan["requirements"]["project_name"]))
    st.caption("Development plan · Review proposed features and assumptions before implementation.")

    with st.expander("Original project idea"):
        st.markdown(escape_text(plan["idea"]))

    download_left, download_right = st.columns(2)
    download_left.download_button(
        "Download plan (.md)", markdown_report(plan),
        "RequirementIQ_Specification.md", "text/markdown", use_container_width=True,
    )
    download_right.download_button(
        "Download structured data (.json)", json.dumps(plan, indent=2, ensure_ascii=False),
        "RequirementIQ_Specification.json", "application/json", use_container_width=True,
    )

    modules = section_blocks(plan)
    selection = st.selectbox(
        "View section",
        ["Full plan"] + list(modules.keys()),
        key="report_section",
    )

    # The report is a single readable document by default.
    # The dropdown lets users jump directly to an individual section.
    for heading, blocks in modules.items():
        if selection == "Full plan" or selection == heading:
            st.header(heading)
            for block in blocks:
                with st.container(border=True):
                    st.markdown(block)
