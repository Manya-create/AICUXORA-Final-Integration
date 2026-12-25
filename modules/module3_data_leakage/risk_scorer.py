
if __package__:
    from .detector import detect_sensitive_data
else:
    from detector import detect_sensitive_data

# Risk points for each sensitive entity
RISK_WEIGHTS = {
    "EMAIL_ADDRESS": 10,
    "PHONE_NUMBER": 15,
    "AADHAAR_ID_CANDIDATE": 25,
    "PASSWORD": 30,
    "API_KEY": 35,
    "AUTH_TOKEN": 35,
    "DATABASE_CREDENTIAL": 40,
    "CREDIT_CARD": 30,
    "PERSON": 10
}


def calculate_risk(text):

    # Detect sensitive information
    detected_entities = detect_sensitive_data(text)

    risk_score = 0

    # Calculate total risk
    for entity in detected_entities:

        entity_type = entity["entity_type"]

        points = RISK_WEIGHTS.get(entity_type, 5)

        risk_score += points

    # Maximum risk score is 100
    risk_score = min(risk_score, 100)

    # Determine risk level
    if risk_score >= 70:
        risk_level = "HIGH"

    elif risk_score >= 30:
        risk_level = "MEDIUM"

    else:
        risk_level = "LOW"

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "detected_entities": detected_entities
    }


if __name__ == "__main__":

    sample_text = """
    Email: alice@example.com
    Phone: +1 415 555 2671
    API_KEY: ABCDEFGHIJKLMNOP123456
    Password: TestPass123!
    """

    result = calculate_risk(sample_text)

    print("DATA LEAKAGE RISK REPORT")
    print("-----------------------")
    print("Risk Score:", result["risk_score"])
    print("Risk Level:", result["risk_level"])

    print("\nDetected Information:")

    for entity in result["detected_entities"]:
        print(
            entity["entity_type"],
            "- Confidence:",
            entity["score"]
        )
