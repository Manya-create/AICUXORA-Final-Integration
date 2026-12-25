
import pandas as pd
import streamlit as st
import config

from components.charts import bar, decision_donut
from components.metric_cards import metric_row
from services import api_client


st.title("🛡️ Zero-Trust AI Guardrail")
st.caption("Prompt-injection firewall overview")

token = st.session_state.get("access_token")

if not token:
    st.warning("Please log in to view the dashboard.")
    st.stop()


# Load persistent backend history.
try:
    history_response = api_client.get_scans(token)
    scans = history_response.get("scans", [])

    history_by_id = {}

    module_names = {
        "direct_injection": "direct",
        "indirect_injection": "indirect",
        "data_leakage": "leakage",
        "hallucination": "hallucination",
    }

    for scan in scans:
        try:
            report = api_client.get_report_for_scan(scan["id"], token)

            modules = {
                key: {
                    "status": "unavailable",
                    "detected": False,
                    "risk_score": 0,
                    "category": config.MODULES[key][0],
                    "explanation": "No saved result."
                }
                for key in config.MODULES
            }

            saved_modules = report.get("module_results") or []

            if isinstance(saved_modules, list):
                for item in saved_modules:
                    if not isinstance(item, dict):
                        continue

                    key = module_names.get(item.get("module"))
                    if key in modules:
                        modules[key] = {
                            "status": "ok",
                            "detected": bool(item.get("detected", False)),
                            "risk_score": float(item.get("risk_score") or 0),
                            "category": config.MODULES[key][0],
                            "explanation": str(
                                item.get("reason") or item.get("status") or ""
                            )
                        }

            history_by_id[scan["id"]] = {
                "id": scan["id"],
                "time": str(scan.get("created_at", "")),
                "input_type": "saved scan",
                "risk": {
                    "risk_score": report.get(
                        "risk_score",
                        scan.get("overall_risk_score", 0)
                    ),
                    "decision": report.get(
                        "decision",
                        scan.get("decision", "UNAVAILABLE")
                    )
                },
                "modules": modules
            }

        except api_client.APIError:
            continue

    # Prefer richer records from the current Streamlit session.
    for record in st.session_state.get("history", []):
        history_by_id[record["id"]] = record

    history = sorted(
        history_by_id.values(),
        key=lambda record: record["time"],
        reverse=True
    )

except api_client.APIError as error:
    st.error(f"Could not load dashboard history: {error}")
    st.stop()


# Calculate dashboard metrics.
decided = [record for record in history if record.get("risk")]
decisions = [record["risk"]["decision"] for record in decided]

average = (
    f"{sum(record['risk']['risk_score'] for record in decided) / len(decided):.0f}/100"
    if decided else "N/A"
)

metric_row([
    ("Total analyzed", len(history), "#3B82F6"),
    ("Safe", decisions.count("ALLOW"), "#22C55E"),
    ("Suspicious", decisions.count("REVIEW") + decisions.count("REDACT"), "#FBBF24"),
    ("Blocked", decisions.count("BLOCK"), "#F43F5E"),
    ("Average risk", average, "#A855F7")
])

if not history:
    st.info("No saved activity yet. Start on the PromptGuard page.")
    st.stop()


# Charts.
left, right = st.columns(2)

with left:
    if decisions:
        decision_donut({
            decision: decisions.count(decision)
            for decision in sorted(set(decisions))
        })

with right:
    bar(
        [module[0] for module in config.MODULES.values()],
        [
            sum(
                bool(record["modules"][key].get("detected"))
                for record in history
            )
            for key in config.MODULES
        ],
        "Detections by module"
    )


# Recent activity.
st.subheader("Recent activity")

st.dataframe(
    pd.DataFrame([
        {
            "ID": record["id"],
            "Time": record["time"],
            "Input": record["input_type"],
            "Score": (
                record["risk"]["risk_score"]
                if record.get("risk") else None
            ),
            "Decision": (
                record["risk"]["decision"]
                if record.get("risk") else "UNAVAILABLE"
            )
        }
        for record in history[:10]
    ]),
    hide_index=True
)
