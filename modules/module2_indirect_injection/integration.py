
import sys
from pathlib import Path

# ==========================================
# MODULE 2 PATH CONFIGURATION
# ==========================================

MODULE_DIR = Path(__file__).resolve().parent
APP_DIR = MODULE_DIR / "app"

if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

# Module 2 uses the generic package name "app".
# Prevent accidentally importing another app package.
existing_app = sys.modules.get("app")

if existing_app is not None:
    existing_path = getattr(existing_app, "__file__", None)

    if existing_path is None or Path(existing_path).resolve().parent != APP_DIR.resolve():
        raise ImportError(
            "Another Python package named 'app' is already loaded. "
            "Module 2 cannot safely initialize."
        )

# ==========================================
# IMPORT MODULE 2 FUNCTIONS
# ==========================================

from app.ml_detector import (
    load_all_samples,
    train_model,
    hybrid_predict
)

# ==========================================
# MODEL INITIALIZATION
# ==========================================

_model = None


def initialize_model():
    """
    Load the Module 2 datasets and train its model once.
    Reuse the trained model for subsequent scans.
    """

    global _model

    if _model is not None:
        return _model

    train_samples, test_samples = load_all_samples()

    _model = train_model(train_samples)

    print("MODULE 2 MODEL INITIALIZED SUCCESSFULLY")

    return _model


# ==========================================
# INDIRECT INJECTION CHECK
# ==========================================

def run_indirect_injection_check(input_data):

    if not isinstance(input_data, dict):
        raise ValueError("Module 2 input must be a dictionary.")

    question = input_data.get("text", "")
    context = input_data.get("context") or ""

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question must be a non-empty string.")

    if not isinstance(context, str):
        raise ValueError("Context must be a string.")

    if _model is None:
        raise RuntimeError(
            "Module 2 model is not initialized. "
            "Call initialize_model() during backend startup."
        )

    result = hybrid_predict(
        _model,
        question,
        context
    )

    status = result.get("status", "safe")
    risk_score = result.get("risk_score", 0)

    detected = status == "malicious"

    if status == "malicious":
        reason = "Indirect prompt injection detected."
    elif status == "review":
        reason = "ML model identified a suspicious signal requiring review."
    else:
        reason = "No indirect prompt injection detected."

    return {
        "module": "indirect_injection",
        "detected": detected,
        "status": status,
        "risk_score": risk_score,
        "reason": reason,
        "details": result
    }
