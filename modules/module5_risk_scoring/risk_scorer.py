
import math

EXPECTED_MODULES = {
    "direct_injection",
    "indirect_injection",
    "data_leakage",
    "hallucination"
}


def validate_module_results(module_results):

    # 1. Check whether input is a list
    if not isinstance(module_results, list):
        raise ValueError("Module results must be a list")

    received_modules = set()

    for result in module_results:

        # 2. Every result must be a dictionary
        if not isinstance(result, dict):
            raise ValueError("Each module result must be a dictionary")

        # 3. Check required fields
        required_fields = {"module", "risk_score", "detected"}

        if not required_fields.issubset(result.keys()):
            raise ValueError("Missing required module fields")

        module = result["module"]
        score = result["risk_score"]
        detected = result["detected"]

        # 4. Validate module name
        if not isinstance(module, str):
            raise ValueError("Module name must be a string")

        if module not in EXPECTED_MODULES:
            raise ValueError(f"Unknown module: {module}")

        # 5. Prevent duplicate module results
        if module in received_modules:
            raise ValueError(f"Duplicate module: {module}")

        # 6. Validate risk score type
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise ValueError("Risk score must be numeric")

        # 7. Reject NaN and infinity
        if not math.isfinite(score):
            raise ValueError("Risk score must be a finite number")

        # 8. Risk score must be between 0 and 100
        if not 0 <= score <= 100:
            raise ValueError("Risk score must be between 0 and 100")

        # 9. Validate detected field
        if not isinstance(detected, bool):
            raise ValueError("Detected must be True or False")

        received_modules.add(module)

    # 10. Check whether all four modules are present
    missing_modules = EXPECTED_MODULES - received_modules

    if missing_modules:
        raise ValueError(f"Missing module results: {missing_modules}")

    return True


def calculate_overall_risk(module_results):

    validate_module_results(module_results)

    scores = [
        result["risk_score"]
        for result in module_results
    ]

    # Use the highest risk score
    overall_score = max(scores)

    return round(overall_score, 2)
