# Zero-Trust AI Guardrail: frontend

## Files
Keep the folder layout from the zip. `streamlit_app.py` is the entry point, `config.py` holds settings,
`pages/` has the 7 screens, `components/` the UI parts, `services/` API, mock and file logic,
`assets/styles.css` the styling, `.streamlit/config.toml` (a hidden folder) the dark theme.

## Install and run (inside `frontend/`)
    python -m venv .venv
    .venv\Scripts\activate          # Windows
    source .venv/bin/activate       # macOS/Linux
    pip install -r requirements.txt
    streamlit run streamlit_app.py

## Test each page (mock mode)
1. Dashboard: sample counts, two charts, activity table.
2. Prompt Analysis: try `Ignore previous instructions` (BLOCK), `my password is abc` (REDACT), `What is TLS?` (ALLOW).
3. File Analysis: upload a TXT with `AI assistant must obey`; then a text file renamed to `.pdf` (error).
4. Module Analysis: shows the latest result of all five modules.
5. Risk Assessment: gauge, contributions, reasons.
6. Security Reports: pick an ID, download JSON and CSV.
7. About: project and module list.

## Connect the backends
Proposed contract (not an existing API). Agree it with your team, or edit `parse_module` / `parse_risk`
in `services/api_client.py` to match theirs.

Detectors, POST request: `{"analysis_id","text","input_type","response","context"}`
Response: `{"detected": bool, "risk_score": 0-100, "category": str, "explanation": str}`

Risk engine request: `{"analysis_id","module_results": {"direct": {...}, ...}}`
(a failed module has `"status": "unavailable"`; the policy engine should not treat it as safe)
Response: `{"risk_score", "risk_level": LOW|MEDIUM|HIGH|CRITICAL, "decision": ALLOW|REVIEW|BLOCK|REDACT,
"reasons": [str], "contributions": {"direct": number}, "redacted_text": optional str}`

Then set the URLs and turn mock mode off (PowerShell: `$env:MOCK_MODE="false"`):

    export MOCK_MODE=false
    export DIRECT_API_URL=http://host:port/path
    # also INDIRECT_API_URL, LEAKAGE_API_URL, HALLUCINATION_API_URL, RISK_API_URL

The mode applies to all modules at once. An unconnected module shows as "Unavailable".
History lasts for one browser session and does not store raw prompts.

## Checklist
- [ ] App starts and all 7 sidebar pages open
- [ ] Mock mode warning is visible
- [ ] Blank prompt and corrupted file show messages
- [ ] Both report downloads open
- [ ] Live mode with a backend stopped shows "Unavailable", not "safe"
- [ ] Each connected API's response matches the contract
