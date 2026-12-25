# =====================================================
# MODULE 5: DECISION ENGINE
# =====================================================

if __package__:
    from .risk_scorer import (
        validate_module_results,
        calculate_overall_risk
    )
    from .policy_engine import apply_security_policy
else:
    from risk_scorer import (
        validate_module_results,
        calculate_overall_risk
    )
    from policy_engine import apply_security_policy


def make_final_decision(module_results):

    # Step 1: Validate all module results
    validate_module_results(module_results)

    # Step 2: Calculate overall risk score
    overall_risk_score = calculate_overall_risk(
        module_results
    )

    # Step 3: Apply security policies
    policy_result = apply_security_policy(
        module_results,
        overall_risk_score
    )

    # Step 4: Prepare final output
    final_output = {
        "overall_risk_score": overall_risk_score,
        "decision": policy_result["decision"],
        "reason": policy_result["reason"],
        "module_results": module_results
    }

    return final_output
