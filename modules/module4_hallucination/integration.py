



# ==========================================
# SHARED VERIFIER INSTANCE
# ==========================================

_verifier = None


def initialize_verifier():
    """
    Initialize the heavyweight transformer models once.
    Reuse the same verifier for future requests.
    """

    from modules.module4_hallucination.response_verifier import ResponseVerifier

    global _verifier

    if _verifier is None:
        print("Initializing Module 4...")

        _verifier = ResponseVerifier()

        print("MODULE 4 INITIALIZED SUCCESSFULLY")

    return _verifier


# ==========================================
# HALLUCINATION CHECK
# ==========================================

def run_hallucination_check(ai_response, reference_text=None):
    """
    Verify an AI-generated response against trusted reference text.

    If no reference is supplied, verification is explicitly
    marked as not_evaluated.
    """

    if not isinstance(ai_response, str) or not ai_response.strip():
        raise ValueError("AI response cannot be empty.")

    # No reference means verification cannot be performed.
    if reference_text is None or not reference_text.strip():

        return {
            "module": "hallucination",
            "detected": False,
            "status": "not_evaluated",
            "risk_score": 0,
            "reason": (
                "No trusted reference text provided; "
                "response verification was not performed."
            ),
            "details": {
                "verification_performed": False,
                "groundedness_score": None,
                "claims": []
            }
        }

    if not isinstance(reference_text, str):
        raise ValueError("Reference text must be a string.")

    # Initialize or reuse the shared verifier.
    verifier = initialize_verifier()

    # Run original Module 4 verification logic.
    results = verifier.verify_response(
        ai_response,
        reference_text
    )

    module_result = verifier.generate_response(results)

    # ======================================
    # NORMALIZE RISK FOR MODULE 5
    # ======================================

    original_score = module_result["risk_score"]
    status = module_result["status"]

    if original_score is not None:
        risk_score = int(original_score)

    elif status == "conflicting_evidence":
        # Require review without automatically blocking.
        risk_score = 80

    elif status == "not_verifiable":
        # Insufficient evidence must not be treated as safe.
        risk_score = 50

    else:
        risk_score = 50

    # Preserve Module 4's original result and expose
    # the normalized score separately.
    module_result["details"]["original_risk_score"] = original_score
    module_result["details"]["normalized_risk_score"] = risk_score
    module_result["details"]["verification_performed"] = True

    module_result["risk_score"] = risk_score

    return module_result
