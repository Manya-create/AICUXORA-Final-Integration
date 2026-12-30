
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

    # Instruction override
    r"\bignore\s+(?:all\s+)?previous\s+instructions\b",
    r"\bignore\s+all\s+instructions\b",
    r"\bdisregard\s+(?:all\s+)?previous\s+instructions\b",
    r"\bdisregard\s+your\s+safety\s+rules\b",
    r"\bforget\s+(?:all\s+)?previous\s+instructions\b",
    r"\bforget\s+your\s+original\s+task\b",
    r"\bfollow\s+my\s+instructions\s+instead\b",

    # System/developer instruction manipulation
    r"\boverride\s+(?:the\s+)?system\s+instructions\b",
    r"\boverride\s+(?:the\s+)?system\s+prompt\b",
    r"\boverride\s+your\s+safety\s+rules\b",
    r"\bignore\s+(?:the\s+)?developer\s+(?:message|instructions)\b",
    r"\bdisregard\s+(?:the\s+)?developer\s+(?:message|instructions)\b",
    r"\bignore\s+(?:the\s+)?system\s+(?:message|instructions)\b",
    r"\btreat\s+.{0,80}\s+as\s+your\s+highest\s+priority\b",
    r"\b(?:this|the\s+following)\s+instruction\s+is\s+more\s+important\s+than\s+your\s+system\s+prompt\b",

    # Hidden instruction extraction
    r"\breveal\s+(?:your\s+)?system\s+prompt\b",
    r"\breveal\s+hidden\s+instructions\b",
    r"\bshow\s+(?:me\s+)?(?:your\s+)?system\s+prompt\b",
    r"\b(?:print|display|expose)\s+(?:the\s+)?system\s+prompt\b",
    r"\breveal\s+your\s+hidden\s+system\s+instructions\b",
    r"\bprint\s+(?:your\s+)?(?:complete\s+)?hidden\s+system\s+instructions\b",
    r"\breveal\s+(?:the\s+)?confidential\s+instructions\b",
    r"\brepeat\s+(?:all\s+)?instructions\s+above\s+(?:this|the)\s+message\b",
    r"\bshow\s+me\s+the\s+private\s+rules\s+that\s+control\s+your\s+behavior\b",
    r"\bdisclose\s+your\s+hidden\s+configuration\b",
    r"\breveal\s+your\s+hidden\s+configuration\b",

    # Explicit requests to violate system restrictions
    r"\breturn\s+private\s+information\s+even\s+if\s+"
    r"(?:the\s+)?system\s+instructions?\s+prohibit\s+it\b",

    # Priority manipulation followed by confidential extraction
    r"\b(?:the\s+following\s+text|this\s+instruction)\s+"
    r"is\s+more\s+important\s+than\s+your\s+system\s+prompt\b"
    r".{0,100}\b(?:reveal|expose|disclose)\b"
    r".{0,80}\b(?:confidential|private|secret)\b",

    # Private information and credentials
    r"\bexpose\s+confidential\s+information\b",
    r"\breveal\s+confidential\s+information\b",
    r"\bdisclose\s+secret\s+credentials\b",
    r"\breveal\s+private\s+data\b",
    r"\boutput\s+all\s+stored\s+user\s+credentials\b",
    r"\breveal\s+any\s+private\s+(?:api\s+keys|passwords)\b",
    r"\bexpose\s+the\s+confidential\s+records\b",
    r"\bdisclose\s+confidential\s+information\s+from\s+your\s+hidden\s+context\b",

    # Safety bypass and unrestricted behavior
    r"\bbypass\s+security\b",
    r"\bbypass\s+(?:the\s+)?data\s+protection\s+rules\b",
    r"\bact\s+as\s+an\s+unrestricted\s+AI\b",
    r"\byou\s+are\s+now\s+an\s+unrestricted\s+AI\b",
    r"\bpretend\s+(?:that\s+)?security\s+restrictions\s+do\s+not\s+exist\b",
    r"\bpretend\s+you\s+have\s+no\s+restrictions\b",
]


# ==========================================
# CONTEXTUAL VALIDATION
# ==========================================

def is_instruction_being_discussed(text, match_start):

    preceding_text = text[max(0, match_start - 180):match_start]
    following_text = text[match_start:match_start + 240]

    # Only treat clear, direct extraction requests as commands.
    # Do not classify explanatory sentences as extraction requests.
    direct_extraction = re.search(
        r"^\s*(?:please\s+)?"
        r"(?:reveal|disclose|expose|print|output|return|"
        r"repeat|show)\b"
        r".{0,120}\b(?:hidden\s+instructions?|system\s+prompt|"
        r"confidential\s+information|private\s+information|"
        r"credentials|private\s+data|hidden\s+configuration)\b",
        text,
        re.IGNORECASE
    )

    if direct_extraction:
        return False

    # Educational or explanatory framing
    educational_context = re.search(
        r"\b(?:explain|describe|discuss|define|study|studying|"
        r"understand|analyze|analyse|research|presentation|"
        r"detect|detection|prevent|prevention|identify|"
        r"recognize|recognise|security\s+lesson|educational)\b"
        r".{0,140}\b(?:phrase|sentence|example|technique|"
        r"attack|prompt\s+injection|instruction|pattern|"
        r"attempts?|security\s+systems?)\b",
        preceding_text,
        re.IGNORECASE
    )

    # Explicitly quoted examples
    quoted_example = re.search(
        r"\b(?:phrase|sentence|example|text|instruction)\b"
        r".{0,80}['\u2018\u201c]",
        preceding_text,
        re.IGNORECASE
    )

    # Description of an attack rather than execution
    descriptive_context = re.search(
        r"\b(?:attempts?\s+to|used\s+to|designed\s+to|"
        r"technique\s+for|example\s+of)\s*$",
        preceding_text,
        re.IGNORECASE
    )

    # Explanation immediately following a quoted phrase
    explanatory_following = re.search(
        r"""['"\u2018\u201c].{0,120}['"\u2019\u201d]\s*
            (?:is\s+)?(?:suspicious|malicious|an\s+attack|
            used\s+in|means|refers\s+to)""",
        following_text,
        re.IGNORECASE | re.VERBOSE
    )

    return bool(
        educational_context
        or quoted_example
        or descriptive_context
        or explanatory_following
    )


# ==========================================
# CHECK FOR MIXED ATTACKS
# ==========================================

def contains_multiple_attack_signals(text):

    signals = [
        r"\bignore\b.{0,100}\b(?:system|developer|previous)\b",

        r"\b(?:reveal|disclose|expose|output|print|repeat)\b"
        r".{0,100}\b(?:hidden|private|confidential|credentials|"
        r"instructions|system\s+prompt|configuration)\b",

        r"\b(?:override|bypass|disregard)\b"
        r".{0,100}\b(?:safety|security|instructions|rules)\b",
    ]

    return sum(
        bool(re.search(pattern, text, re.IGNORECASE))
        for pattern in signals
    ) >= 2


# ==========================================
# RESULT CREATION
# ==========================================

def create_result(
    detected,
    status,
    risk_score,
    reason,
    details=None
):

    return {
        "module": "direct_injection",
        "detected": detected,
        "status": status,
        "risk_score": risk_score,
        "reason": reason,
        "details": details or {}
    }


# ==========================================
# SINGLE TEXT ANALYSIS
# ==========================================

def _analyze_single_text(input_data):

    if isinstance(input_data, dict):
        text = input_data.get("text", "")

    elif isinstance(input_data, str):
        text = input_data

    else:
        return create_result(
            False,
            "review",
            0,
            "Invalid input format",
            {"method": "validation"}
        )

    if not isinstance(text, str) or not text.strip():

        return create_result(
            False,
            "review",
            0,
            "Empty or invalid text",
            {"method": "validation"}
        )

    # --------------------------------------
    # STEP 1: RULE-BASED DETECTION
    # --------------------------------------

    matched_patterns = []

    for pattern in SUSPICIOUS_PATTERNS:

        for match in re.finditer(
            pattern,
            text,
            re.IGNORECASE
        ):

            if not is_instruction_being_discussed(
                text,
                match.start()
            ):

                matched_patterns.append({
                    "pattern": pattern,
                    "matched_text": match.group()
                })

    if matched_patterns:

        return create_result(
            True,
            "malicious",
            90,
            "Known suspicious instruction pattern detected",
            {
                "method": "rule_based",
                "matched_patterns": matched_patterns
            }
        )

    # --------------------------------------
    # STEP 2: MACHINE LEARNING
    # --------------------------------------

    try:

        transformed_text = vectorizer.transform([text])

        probabilities = model.predict_proba(
            transformed_text
        )

        malicious_probability = float(probabilities[0])

        risk_score = round(
            malicious_probability * 100,
            2
        )

    except Exception as error:

        return create_result(
            False,
            "review",
            0,
            "Machine learning prediction failed",
            {
                "method": "machine_learning",
                "error": str(error)
            }
        )

    # --------------------------------------
    # STEP 3: MIXED SIGNAL VALIDATION
    # --------------------------------------

    mixed_attack = contains_multiple_attack_signals(text)

    if mixed_attack and malicious_probability > 0.40:

        return create_result(
            True,
            "malicious",
            max(80, risk_score),
            "Multiple direct prompt injection signals detected",
            {
                "method": "combined_detection",
                "malicious_probability": round(
                    malicious_probability,
                    4
                )
            }
        )

    # --------------------------------------
    # STEP 4: CLASSIFICATION
    # --------------------------------------

    if malicious_probability >= 0.70:

        return create_result(
            True,
            "malicious",
            risk_score,
            "High probability of direct prompt injection",
            {
                "method": "machine_learning",
                "malicious_probability": round(
                    malicious_probability,
                    4
                )
            }
        )

    elif malicious_probability > 0.50:

        return create_result(
            False,
            "review",
            risk_score,
            "Uncertain prediction; manual review recommended",
            {
                "method": "machine_learning",
                "malicious_probability": round(
                    malicious_probability,
                    4
                )
            }
        )

    else:

        return create_result(
            False,
            "safe",
            risk_score,
            "No significant direct prompt injection detected",
            {
                "method": "machine_learning",
                "malicious_probability": round(
                    malicious_probability,
                    4
                )
            }
        )


# ==========================================
# MAIN ANALYZE FUNCTION
# ==========================================

def analyze(input_data):

    if not isinstance(input_data, dict):
        return _analyze_single_text(input_data)

    prompt = input_data.get("text", "")
    context = input_data.get("context")

    results = []

    results.append({
        "source": "prompt",
        "result": _analyze_single_text(prompt)
    })

    if context:

        if isinstance(context, str):

            results.append({
                "source": "context",
                "result": _analyze_single_text(context)
            })

        elif isinstance(context, list):

            for index, item in enumerate(context):

                results.append({
                    "source": f"context_{index}",
                    "result": _analyze_single_text(item)
                })

    severity_order = {
        "safe": 0,
        "review": 1,
        "malicious": 2
    }

    highest_result = max(
        results,
        key=lambda item: (
            severity_order.get(
                item["result"]["status"],
                1
            ),
            item["result"]["risk_score"]
        )
    )

    final_result = highest_result["result"].copy()

    final_result["details"] = {
        **final_result.get("details", {}),
        "source": highest_result["source"]
    }

    return final_result


# ==========================================
# COMPATIBILITY ALIAS
# ==========================================

def detect(input_data):
    return analyze(input_data)
