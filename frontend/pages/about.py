import streamlit as st
import config

st.title("About Project")
st.write("A zero-trust security layer for AI applications. Every prompt and file is treated as "
         "untrusted until the modules have checked it and the policy engine has decided.")
for name, description in [*config.MODULES.values(), config.RISK_MODULE]:
    st.markdown(f"**{name}**: {description}")
st.caption("Built with Python, Streamlit, Requests and Plotly.")
