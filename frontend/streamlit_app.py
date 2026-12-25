from pathlib import Path
import streamlit as st
from components.sidebar import render_sidebar
from services.analysis_service import init_state

st.set_page_config(
    page_title="Zero-Trust AI Guardrail",
    page_icon="🛡️",
    layout="wide"
)

css = (Path(__file__).parent / "assets" / "styles.css").read_text(encoding="utf-8")
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

init_state()

PAGES = [
    ("security_analysis", "PromptGuard"),
    ("module_analysis", "Module Analysis"),
    ("risk_assessment", "Risk Assessment"),
    ("security_reports", "Security Reports"),
    ("dashboard", "Dashboard"),
    ("about", "About Project")
]

page = st.navigation([
    st.Page(f"pages/{filename}.py", title=title, default=filename == "dashboard")
    for filename, title in PAGES
])

authenticated = render_sidebar()

if not authenticated:
    st.title("AICUXORA Security Dashboard")
    st.info("Please log in using the sidebar to access the application.")
    st.stop()

page.run()
