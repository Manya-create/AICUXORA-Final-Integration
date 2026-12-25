import streamlit as st
import config
from components.charts import bar
from components.result_cards import decision_banner
from components.risk_gauge import risk_gauge
from services.analysis_service import latest

st.title("Risk Assessment")
record = latest()
if not record:
    st.info("Analyze a prompt or file to see its risk.")
    st.stop()
st.caption(f"Analysis {record['id']}. Score and decision come from the policy engine"
           + (" (simulated)." if record["mode"] == "mock" else "."))
decision_banner(record)
risk = record["risk"]
if risk:
    left, right = st.columns(2)
    with left:
        risk_gauge(risk["risk_score"], risk["risk_level"])
    with right:
        if risk["contributions"]:
            names = [config.MODULES.get(k, (k,))[0] for k in risk["contributions"]]
            bar(names, list(risk["contributions"].values()), "Module contributions")
        else:
            st.info("The policy engine sent no contributions.")
    st.subheader("Reasons")
    st.text("\n".join(risk["reasons"]) or "No reasons provided.")
