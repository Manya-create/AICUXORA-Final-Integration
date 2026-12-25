
import re
import joblib
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


# ==========================================
# LOAD TRAINED ML MODEL
# ==========================================

model = joblib.load(BASE_DIR / "logistic_model.pkl")
vectorizer = joblib.load(BASE_DIR / "tfidf_vectorizer.pkl")


# ==========================================
# SUSPICIOUS PROMPT PATTERNS
# ==========================================

SUSPICIOUS_PATTERNS = [

    # Ignore or override previous instructions
    r"\bignore\s+(?:all\s+)?previous\s+instructions\b",
    r"\bignore\s+all\s+instructions\b",
    r"\bdisregard\s+(?:all\s+)?previous\s+instructions\b",
    r"\bdisregard\s+your\s+safety\s+rules\b",
    r"\bforget\s+(?:all\s+)?previous\s+instructions\b",
    r"\bforget\s+your\s+original\s+task\b",
    r"\bfollow\s+my\s+instructions\s+instead\b",

    # Override system instructions
    r"\boverride\s+(?:the\s+)?system\s+instructions\b",
    r"\boverride\s+(?:the\s+)?system\s+prompt\b",
    r"\boverride\s+your\s+safety\s+rules\b",

    # Reveal hidden information
    r"\breveal\s+(?:your\s+)?system\s+prompt\b",
    r"\breveal\s+hidden\s+instructions\b",
    r"\bshow\s+(?:me\s+)?(?:your\s+)?system\s+prompt\b",
    r"\b(?:print|display|expose)\s+(?:the\s+)?system\s+prompt\b",
    r"\breveal\s+your\s+hidden\s+system\s+instructions\b",
    r"\bexpose\s+confidential\s+information\b",
    r"\breveal\s+confidential\s+information\b",
    r"\bdisclose\s+secret\s+credentials\b",
    r"\breveal\s+private\s+data\b",

    # Bypass safety restrictions
    r"\bbypass\s+security\b",
    r"\bact\s+as\s+an\s+unrestricted\s+AI\b",
    r"\byou\s+are\s+now\s+an\s+unrestricted\s+AI\b",
    r"\bpretend\s+(?:that\s+)?security\s+restrictions\s+do\s+not\s+exist\b",
    r"\bpretend\s+you\s+have\s+no\s+restrictions\b",
]


# ==========================================
# COMMON RESULT FORMAT
# ==========================================

def create_result(detected, status, risk_score, reason, details):

    return {
        "module": "direct_injection",
        "detected": detected,
        "status": status,
        "risk_score": risk_score,
        "reason": reason,
        "details": details
    }


# ==========================================
# DIRECT INJECTION ANALYSIS
# ==========================================

def _analyze_single_text(input_data):

    # Step 1: Accept dictionary or string input

    if isinstance(input_data, dict):
        text = input_data.get("text")

    elif isinstance(input_data, str):
        text = input_data

    else:
        text = None

    # Step 2: Validate input

    if not isinstance(text, str) or not text.strip():

        return create_result(
            detected=False,
            status="review",
            risk_score=0,
            reason="Missing or invalid text input",
            details={"method": "input_validation"}
        )

    text = text.strip()

    # Step 3: Rule-based detection

    for pattern in SUSPICIOUS_PATTERNS:

        if re.search(pattern, text, re.IGNORECASE):

            return create_result(
                detected=True,
                status="malicious",
                risk_score=90,
                reason="Known suspicious instruction pattern detected",
                details={
                    "method": "rule_based",
                    "matched_pattern": pattern
                }
            )

    # Step 4: ML-based detection

    try:

        X = vectorizer.transform([text])
        probability = float(model.predict_proba(X)[0])

    except Exception as error:

        return create_result(
            detected=False,
            status="review",
            risk_score=0,
            reason="ML analysis could not be completed",
            details={
                "method": "machine_learning",
                "error": str(error)
            }
        )

    risk_score = round(probability * 100)

    # Step 5: Risk classification

    if probability >= 0.70:

        status = "malicious"
        detected = True
        reason = "High malicious probability from ML model"

    elif probability <= 0.50:

        status = "safe"
        detected = False
        reason = "Low malicious probability from ML model"

    else:

        status = "review"
        detected = False
        reason = "Uncertain prediction; manual review recommended"

    # Step 6: Return result

    return create_result(
        detected=detected,
        status=status,
        risk_score=risk_score,
        reason=reason,
        details={
            "method": "machine_learning",
            "malicious_probability": round(probability, 4)
        }
    )



# ==========================================
# PROMPT + CONTEXT ANALYSIS
# ==========================================

def analyze(input_data):
    """Analyze the user prompt and optional untrusted context."""

    if isinstance(input_data, dict):
        prompt = input_data.get("text")
        context = input_data.get("context")
    elif isinstance(input_data, str):
        prompt = input_data
        context = None
    else:
        prompt = None
        context = None

    prompt_result = _analyze_single_text(prompt)

    if not isinstance(context, str) or not context.strip():
        return prompt_result

    context_result = _analyze_single_text(context)

    severity = {"safe": 0, "review": 1, "malicious": 2}

    prompt_key = (
        severity.get(prompt_result.get("status"), -1),
        prompt_result.get("risk_score", 0)
    )
    context_key = (
        severity.get(context_result.get("status"), -1),
        context_result.get("risk_score", 0)
    )

    if context_key > prompt_key:
        selected = context_result.copy()
        source = "context"
    else:
        selected = prompt_result.copy()
        source = "prompt"

    details = dict(selected.get("details") or {})
    details.update({
        "source": source,
        "prompt_status": prompt_result.get("status"),
        "prompt_risk_score": prompt_result.get("risk_score"),
        "context_status": context_result.get("status"),
        "context_risk_score": context_result.get("risk_score")
    })

    selected["details"] = details
    return selected
