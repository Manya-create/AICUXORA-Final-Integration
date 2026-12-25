
# =====================================================
# MODULE 5: POLICY ENFORCEMENT
# =====================================================

def apply_security_policy(module_results, overall_risk_score):

    # Rule 1: Critical security violations

    for result in module_results:

        module = result["module"]
        detected = result["detected"]
        risk_score = result["risk_score"]

        # Confirmed critical direct injection
        if (
            module == "direct_injection"
            and detected
            and risk_score >= 85
        ):
            return {
                "decision": "BLOCK",
                "reason": "High direct prompt injection risk"
            }

        # Confirmed unauthorized data disclosure
        if (
            module == "data_leakage"
            and detected
            and result.get("unauthorized_disclosure") is True
        ):
            return {
                "decision": "BLOCK",
                "reason": "Confirmed unauthorized data disclosure"
            }

    # Rule 2: Sensitive information requiring redaction

    for result in module_results:

        if (
            result["module"] == "data_leakage"
            and result["detected"]
            and result.get("redaction_required") is True
        ):
            return {
                "decision": "REDACT",
                "reason": "Sensitive information detected and requires redaction"
            }

    # Rule 3: Score-based decisions

    if overall_risk_score >= 85:

        return {
            "decision": "BLOCK",
            "reason": "Critical overall risk score"
        }

    elif overall_risk_score >= 30:

        return {
            "decision": "REVIEW",
            "reason": "Request requires additional security review"
        }

    else:

        return {
            "decision": "ALLOW",
            "reason": "No significant security risk detected"
        }
