
from modules.module1_direct_injection.integration import (
    run_direct_injection_check,
)

from modules.module2_indirect_injection.integration import (
    initialize_model,
    run_indirect_injection_check,
)

from modules.module3_data_leakage.main import (
    run_data_leakage_prevention,
)

from modules.module4_hallucination.integration import (
    run_hallucination_check,
)

from modules.module5_risk_scoring.decision_engine import (
    make_final_decision,
)

from backend.services.ai_provider import generate_response


# =====================================================
# MODULE 3: SCAN PROMPT AND CONTEXT
# =====================================================

def _run_data_leakage_checks(prompt, context, user_role):
    prompt_result = run_data_leakage_prevention({
        "text": prompt,
        "user_role": user_role,
    })

    context_result = None

    if context:
        context_result = run_data_leakage_prevention({
            "text": context,
            "user_role": user_role,
        })

    detected = prompt_result["detected"] or (
        context_result["detected"] if context_result else False
    )

    unauthorized = (
        prompt_result["unauthorized_disclosure"]
        or (
            context_result["unauthorized_disclosure"]
            if context_result else False
        )
    )

    redaction_required = (
        prompt_result["redaction_required"]
        or (
            context_result["redaction_required"]
            if context_result else False
        )
    )

    risk_scores = [prompt_result["risk_score"]]

    if context_result:
        risk_scores.append(context_result["risk_score"])

    return {
        "module": "data_leakage",
        "detected": detected,
        "status": "detected" if detected else "safe",
        "risk_score": max(risk_scores),
        "reason": (
            "Sensitive information detected in prompt or context."
            if detected
            else "No sensitive information detected."
        ),
        "details": {
            "prompt_check": prompt_result,
            "context_check": context_result,
        },
        "redacted_text": prompt_result["redacted_text"],
        "redacted_context": (
            context_result["redacted_text"]
            if context_result else context
        ),
        "unauthorized_disclosure": unauthorized,
        "redaction_required": redaction_required,
    }


# =====================================================
# RUN MODULES 1, 2 AND 3
# =====================================================

def _run_pre_generation_checks(prompt, context, user_role):

    # Module 1: Direct prompt injection
    module1 = run_direct_injection_check({
        "text": prompt,
        "context": context,
    })

    # Module 2: Indirect prompt injection
    module2 = run_indirect_injection_check({
        "text": prompt,
        "context": context,
    })

    # Module 3: Data leakage in prompt and context
    module3 = _run_data_leakage_checks(
        prompt,
        context,
        user_role,
    )

    return [module1, module2, module3]


# =====================================================
# MODULE 5: PREPARE POLICY RESULTS
# =====================================================

def _prepare_policy_results(module_results):

    policy_results = []

    for result in module_results:
        policy_result = result.copy()

        original_score = result["risk_score"]

        # A safe Module 1 result can contain a raw ML
        # probability score. Do not treat that as detected risk.
        if (
            result.get("status") == "safe"
            and result.get("detected") is False
        ):
            policy_result["original_risk_score"] = original_score
            policy_result["risk_score"] = 0

        policy_results.append(policy_result)

    return policy_results


# =====================================================
# MODULE 5: MAKE SECURITY DECISION
# =====================================================

def _make_decision(module_results):

    # Module 5 requires all four modules.
    # Module 4 runs after AI generation, so use a
    # not-evaluated placeholder before generation.

    results = list(module_results)

    results.append({
        "module": "hallucination",
        "detected": False,
        "status": "not_evaluated",
        "risk_score": 0,
        "reason": "Response verification has not yet been performed.",
        "details": {
            "verification_performed": False,
        },
    })

    policy_results = _prepare_policy_results(results)

    decision_result = make_final_decision(policy_results)

    return decision_result, policy_results


# =====================================================
# MAIN SECURITY PIPELINE
# =====================================================

def run_security_pipeline(
    prompt: str,
    context: str | None = None,
    user_role: str = "user",
    reference_text: str | None = None,
) -> dict:

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt must be a non-empty string.")

    if context is not None and not isinstance(context, str):
        raise ValueError("Context must be a string.")

    if reference_text is not None and not isinstance(reference_text, str):
        raise ValueError("Reference text must be a string.")

    context = context or ""

    # Initialize Module 2 once. Subsequent calls reuse its model.
    initialize_model()

    # -------------------------------------------------
    # STAGE 1: PRE-GENERATION SECURITY CHECKS
    # -------------------------------------------------

    module_results = _run_pre_generation_checks(
        prompt,
        context,
        user_role,
    )

    pre_generation_decision, policy_results = _make_decision(
        module_results
    )

    decision = pre_generation_decision["decision"]
    reason = pre_generation_decision["reason"]
    overall_risk_score = pre_generation_decision["overall_risk_score"]

    redaction_applied = False

    # Preserve the original scan results for audit reporting.
    # These results are not overwritten by the second scan.
    original_module_results = module_results


    # -------------------------------------------------
    # STAGE 2: HANDLE REDACTION
    # -------------------------------------------------

    data_result = next(
        result for result in module_results
        if result["module"] == "data_leakage"
    )

    redaction_required = bool(
        data_result.get("redaction_required")
    )

    if redaction_required:

        sanitized_prompt = data_result.get("redacted_text")
        sanitized_context = data_result.get("redacted_context")

        if not isinstance(sanitized_prompt, str):
            raise RuntimeError(
                "Module 3 did not return sanitized prompt text."
            )

        if context and not isinstance(sanitized_context, str):
            raise RuntimeError(
                "Module 3 did not return sanitized context text."
            )

        prompt = sanitized_prompt
        context = sanitized_context or ""

        redaction_applied = True

    # Only an original REDACT decision may be reconsidered
    # after sanitization. BLOCK and REVIEW remain unchanged.
    if decision == "REDACT" and redaction_required:

        module_results = _run_pre_generation_checks(
            prompt,
            context,
            user_role,
        )

        pre_generation_decision, policy_results = _make_decision(
            module_results
        )

        decision = pre_generation_decision["decision"]
        reason = pre_generation_decision["reason"]
        overall_risk_score = pre_generation_decision["overall_risk_score"]
    # -------------------------------------------------
    # STAGE 3: BLOCK OR REVIEW BEFORE AI GENERATION
    # -------------------------------------------------

    if decision in ("BLOCK", "REVIEW", "REDACT"):

        return {
            "success": True,
            "decision": decision,
            "risk_score": overall_risk_score,
            "reason": reason,
            "response": None,
            "provider": None,
            "model": None,
            "redaction_applied": redaction_applied,

            # Original scan and latest scan are both preserved.
            "original_module_results": original_module_results,
            "module_results": module_results,

            "policy_module_results": policy_results,
            "pre_generation_decision": pre_generation_decision,
            "verification_performed": False,
            "stored_input_text": prompt,
            "stored_context": context or None,
        }

    # -------------------------------------------------
    # STAGE 4: AI GENERATION
    # Only ALLOW reaches this point.
    # -------------------------------------------------

    ai_result = generate_response(
        prompt=prompt,
        context=context or None,
    )

    if not ai_result.get("success"):
        raise RuntimeError("AI response generation was unsuccessful.")

    ai_response = ai_result["response"]

    # -------------------------------------------------
    # STAGE 5: MODULE 4 RESPONSE VERIFICATION
    # -------------------------------------------------

    hallucination_result = run_hallucination_check(
        ai_response=ai_response,
        reference_text=reference_text,
    )

    # -------------------------------------------------
    # STAGE 6: FINAL MODULE 5 DECISION
    # -------------------------------------------------

    final_module_results = module_results + [
        hallucination_result
    ]

    final_policy_results = _prepare_policy_results(
        final_module_results
    )

    final_decision_result = make_final_decision(
        final_policy_results
    )

    # -------------------------------------------------
    # STAGE 7: FINAL OUTPUT
    # -------------------------------------------------

    return {
        "success": True,
        "decision": final_decision_result["decision"],
        "risk_score": final_decision_result["overall_risk_score"],
        "reason": final_decision_result["reason"],
        "response": ai_response,
        "provider": ai_result["provider"],
        "model": ai_result["model"],
        "redaction_applied": redaction_applied,

        # Original scan and latest scan are both preserved.
        "original_module_results": original_module_results,
        "module_results": final_module_results,

        "policy_module_results": final_policy_results,
        "pre_generation_decision": pre_generation_decision,
        "verification_performed": hallucination_result["details"].get(
            "verification_performed", False
        ),
        "stored_input_text": prompt,
        "stored_context": context or None,
    }
