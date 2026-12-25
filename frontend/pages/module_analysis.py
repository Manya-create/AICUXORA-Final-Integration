import streamlit as st
import config
from components.result_cards import decision_banner, module_card
from services.analysis_service import latest

st.title("Module Analysis")
record = latest()
if record:
    st.caption(f"Latest analysis: {record['id']} ({record['input_type']})")
for key in config.MODULES:
    module_card(key, record["modules"][key] if record else None)
with st.container(border=True):
    st.subheader(config.RISK_MODULE[0])
    st.caption(config.RISK_MODULE[1])
    if record:
        decision_banner(record)
        if record["risk"]:
            st.text("Category: policy decision\n" + "\n".join(record["risk"]["reasons"]))
    else:
        st.info("Not analyzed yet.")
