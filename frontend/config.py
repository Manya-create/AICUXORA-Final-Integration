"""Frontend settings."""
import os

# Live backend is the default. Set MOCK_MODE=true to use simulated data.
MOCK_MODE = os.getenv("MOCK_MODE", "false").strip().lower() == "true"

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

MODULES = {
    "direct": ("Direct Prompt Injection", "Finds instructions that try to override system instructions."),
    "indirect": ("Indirect Prompt Injection", "Finds hidden instructions in documents and other content."),
    "leakage": ("Sensitive Data Leakage", "Finds credentials and personal data."),
    "hallucination": ("Hallucination and Groundedness", "Checks generated responses against trusted reference information."),
}

RISK_MODULE = (
    "Risk Scoring and Policy Enforcement",
    "Combines security module results into a final decision."
)

TIMEOUT_SECONDS = 30
MAX_FILE_MB = 5
MAX_CHARS = 50_000
