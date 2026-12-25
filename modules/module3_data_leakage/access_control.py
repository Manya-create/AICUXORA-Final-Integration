
def check_authorization(user_role, detected_entities):

    # Sensitive information that requires special permission
    restricted_entities = [
        "PASSWORD",
        "API_KEY",
        "AUTH_TOKEN",
        "DATABASE_CREDENTIAL",
        "CREDIT_CARD",
        "AADHAAR_ID_CANDIDATE"
    ]

    # Check whether restricted information was detected
    for entity in detected_entities:

        entity_type = entity["entity_type"]

        if entity_type in restricted_entities:

            # Only administrators can access restricted information
            if user_role != "admin":

                return {
                    "authorized": False,
                    "reason": "Unauthorized access to restricted information"
                }

    return {
        "authorized": True,
        "reason": "Access permitted"
    }


if __name__ == "__main__":

    detected_entities = [
        {"entity_type": "EMAIL_ADDRESS"},
        {"entity_type": "API_KEY"},
        {"entity_type": "PASSWORD"}
    ]

    user_role = "user"

    result = check_authorization(
        user_role,
        detected_entities
    )

    print("ACCESS CONTROL REPORT")
    print("---------------------")
    print("User Role:", user_role)
    print("Authorized:", result["authorized"])
    print("Reason:", result["reason"])
