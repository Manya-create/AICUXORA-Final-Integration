
import json
from datetime import datetime


def generate_security_report(
    original_text,
    redacted_text,
    risk_result,
    access_result,
    save_to_file=False
):
    detected_entities = risk_result["detected_entities"]

    # 1. Count detected entity types
    entity_counts = {}

    for entity in detected_entities:
        entity_type = entity["entity_type"]
        entity_counts[entity_type] = (
            entity_counts.get(entity_type, 0) + 1
        )

    # 2. Determine security decision
    if not access_result["authorized"]:
        decision = "BLOCKED"
    elif risk_result["risk_level"] == "HIGH":
        decision = "REVIEW_REQUIRED"
    else:
        decision = "ALLOWED"

    # 3. Build report
    report = {
        "module": "data_leakage",
        "timestamp": datetime.now().isoformat(),
        "risk_score": risk_result["risk_score"],
        "risk_level": risk_result["risk_level"],
        "total_sensitive_entities": len(detected_entities),
        "detected_entity_types": entity_counts,
        "authorization_status": access_result["authorized"],
        "authorization_reason": access_result["reason"],
        "security_decision": decision,
        "redacted_text": redacted_text
    }

    # 4. Save only when explicitly requested
    if save_to_file:
        with open(
            "security_report.json",
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(report, file, indent=4)

    return report


# Independent testing
if __name__ == "__main__":

    sample_text = (
        "Email: alice@example.com, "
        "Password: TestPass123!"
    )

    redacted_text = (
        "Email: [REDACTED], "
        "Password: [REDACTED]"
    )

    risk_result = {
        "risk_score": 50,
        "risk_level": "MEDIUM",
        "detected_entities": [
            {
                "entity_type": "EMAIL_ADDRESS",
                "score": 1.0
            },
            {
                "entity_type": "PASSWORD",
                "score": 0.85
            }
        ]
    }

    access_result = {
        "authorized": False,
        "reason": "Unauthorized access to restricted information"
    }

    report = generate_security_report(
        sample_text,
        redacted_text,
        risk_result,
        access_result,
        save_to_file=True
    )

    print("SECURITY REPORT GENERATED SUCCESSFULLY!")
    print("Security Decision:", report["security_decision"])
    print("Risk Score:", report["risk_score"])
    print(
        "Total Sensitive Entities:",
        report["total_sensitive_entities"]
    )
    print("Original text stored: NO")
    print("Report saved as security_report.json")
