
import csv
import io
import json

import streamlit as st
import config

from components.result_cards import analysis_summary
from services import api_client


def safe_cell(value):
    """Stops spreadsheet formula injection."""
    text = str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def to_csv(record):
    risk = record["risk"] or {}
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "analysis_id", "time", "input_type", "mode",
        "overall_score", "decision", "module", "status",
        "detected", "module_score", "category", "details"
    ])

    for key, module in record["modules"].items():
        row = [
            record["id"], record["time"], record["input_type"],
            record["mode"], risk.get("risk_score", ""),
            risk.get("decision", "UNAVAILABLE"),
            config.MODULES[key][0], module["status"],
            module.get("detected", ""),
            module.get("risk_score", ""),
            module.get("category", ""),
            module["explanation"]
        ]
        writer.writerow([safe_cell(value) for value in row])

    return output.getvalue()


def build_history_record(scan, report):
    """Convert saved backend scan and report into frontend format."""

    details = report.get("details") or {}
    score = report.get("risk_score", scan.get("overall_risk_score", 0))
    decision = report.get("decision", scan.get("decision", "UNAVAILABLE"))

    level_by_decision = {
        "ALLOW": "LOW",
        "REDACT": "MEDIUM",
        "REVIEW": "HIGH",
        "BLOCK": "CRITICAL",
    }

    modules = {
        key: {
            "status": "unavailable",
            "detected": False,
            "risk_score": 0,
            "category": name,
            "explanation": "No saved result for this module."
        }
        for key, (name, _) in config.MODULES.items()
    }

    module_names = {
        "direct_injection": "direct",
        "indirect_injection": "indirect",
        "data_leakage": "leakage",
        "hallucination": "hallucination",
    }

    saved_modules = report.get("module_results") or []

    if isinstance(saved_modules, list):
        for item in saved_modules:
            if not isinstance(item, dict):
                continue

            key = module_names.get(item.get("module"))
            if key not in modules:
                continue

            modules[key] = {
                "status": (
    "review" if str(item.get("status") or "").lower() == "review"
    else "unavailable" if str(item.get("status") or "").lower() in ("not_evaluated", "unavailable", "error")
    else "ok"
),
                "detected": bool(item.get("detected", False)),
                "risk_score": float(item.get("risk_score") or 0),
                "category": config.MODULES[key][0],
                "explanation": str(
                    item.get("reason") or item.get("status") or "No details available."
                )
            }

    return {
        "id": scan["id"],
        "time": str(scan.get("created_at", "")),
        "input_type": "saved scan",
        "mode": "live",
        "modules": modules,
        "risk": {
            "risk_score": float(score),
            "risk_level": level_by_decision.get(decision, "LOW"),
            "decision": decision,
            "reasons": [str(report.get("reason") or "No reason provided.")],
            "contributions": {},
            "redacted_text": report.get("redacted_text"),
        },
        "risk_error": "",
        "response": None,
        "provider": details.get("provider"),
        "model": details.get("model"),
        "redaction_applied": bool(details.get("redaction_applied", False)),
        "verification_performed": bool(details.get("verification_performed", False)),
        "scan_id": scan["id"],
        "report_id": report.get("id"),
    }


st.title("Security Reports")

token = st.session_state.get("access_token")

if not token:
    st.warning("Please log in to view your saved reports.")
    st.stop()

try:
    history_response = api_client.get_scans(token)
    scans = history_response.get("scans", [])

    backend_records = {}

    for scan in scans:
        try:
            report = api_client.get_report_for_scan(scan["id"], token)
            record = build_history_record(scan, report)
            backend_records[record["id"]] = record

        except api_client.APIError:
            continue

    # Prefer richer current-session records when available.
    for record in st.session_state.get("history", []):
        backend_records[record["id"]] = record

except api_client.APIError as error:
    st.error(f"Could not load saved reports: {error}")
    st.stop()

if not backend_records:
    st.info("No reports found. Run a security analysis first.")
    st.stop()

records = dict(
    sorted(
        backend_records.items(),
        key=lambda item: item[1]["time"],
        reverse=True
    )
)

selected_id = st.selectbox("Analysis ID", list(records.keys()))
record = records[selected_id]

st.write(
    f"Date and time: {record['time']} | "
    f"Input: {record['input_type']} | Mode: {record['mode']}"
)

a, b = st.columns(2)

a.download_button(
    "Download JSON",
    json.dumps(record, indent=2, default=str),
    f"report_{record['id']}.json",
    "application/json"
)

b.download_button(
    "Download CSV",
    to_csv(record),
    f"report_{record['id']}.csv",
    "text/csv"
)

analysis_summary(record)

if record["risk"]:
    st.subheader("Threat details")
    st.text("\n".join(record["risk"]["reasons"]))
