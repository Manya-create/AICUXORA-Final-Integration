import streamlit as st
import config
from components.result_cards import analysis_summary
from services.analysis_service import run_and_save

st.title("Prompt Analysis")
prompt = st.text_area("Prompt", height=220, max_chars=config.MAX_CHARS,
                      placeholder="Enter the prompt to check")
with st.expander("Groundedness check (optional)"):
    response = st.text_area("Model response", max_chars=config.MAX_CHARS)
    context = st.text_area("Reference context", max_chars=config.MAX_CHARS)

if st.button("Analyze prompt", type="primary"):
    if not prompt.strip():
        st.warning("Enter a prompt first.")
    else:
        with st.spinner("Analyzing..."):
            record = run_and_save(prompt, "prompt", response=response, context=context)
        analysis_summary(record)
