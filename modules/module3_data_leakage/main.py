
def run_data_leakage_prevention(input_data):

    # Lazy imports: load Module 3 dependencies only when a scan runs.
    try:
        from .detector import detect_sensitive_data
        from .risk_scorer import RISK_WEIGHTS
        from .redactor import redact_sensitive_data
        from .access_control import check_authorization
        from .security_report import generate_security_report
    except ImportError:
        from detector import detect_sensitive_data
        from risk_scorer import RISK_WEIGHTS
        from redactor import redact_sensitive_data
        from access_control import check_authorization
        from security_report import generate_security_report

    text = input_data["text"]
    context = input_data.get("context")
    user_role = input_data.get("user_role", "user")

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Input text must be a non-empty string.")

    if context is not None and not isinstance(context, str):
        raise ValueError("Context must be a string or None.")

    # Step 1: Detect sensitive information in both inputs.
    detected_text = detect_sensitive_data(text)
    detected_context = (
        detect_sensitive_data(context)
        if context and context.strip()
        else []
    )

    detected = detected_text + detected_context

    # Step 2: Calculate combined risk.
    risk_score = sum(
        RISK_WEIGHTS.get(entity["entity_type"], 5)
        for entity in detected
    )
    risk_score = min(risk_score, 100)

    if risk_score >= 70:
        risk_level = "HIGH"
    elif risk_score >= 30:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    risk_result = {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "detected_entities": detected
    }

    # Step 3: Check authorization.
    access_result = check_authorization(user_role, detected)

    # Step 4: Redact both inputs.
    redacted_text = redact_sensitive_data(text)

    redacted_context = (
        redact_sensitive_data(context)
        if context and context.strip()
        else context
    )

    # Step 5: Generate combined security report.
    original_content = text
    redacted_content = redacted_text

    if context:
        original_content += "\n" + context
        redacted_content += "\n" + redacted_context

    report = generate_security_report(
        original_content,
        redacted_content,
        risk_result,
        access_result,
        save_to_file=False
    )

    return {
        "module": "data_leakage",
        "detected": len(detected) > 0,
        "status": report["security_decision"].lower(),
        "risk_score": risk_score,
        "reason": access_result["reason"],
        "details": report,
        "redacted_text": redacted_text,
        "redacted_context": redacted_context,
        "unauthorized_disclosure": not access_result["authorized"],
        "redaction_required": len(detected) > 0
    }


if __name__ == "__main__":

    input_data = {
        "text": "Please process this contact information.",
        "context": "Contact: alice@example.com",
        "user_role": "user"
    }

    result = run_data_leakage_prevention(input_data)

    print("\nFINAL MODULE OUTPUT:")
    print(result)
