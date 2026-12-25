
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

if __package__:
    from .detector import analyze_text
else:
    from detector import analyze_text


# Create anonymizer
anonymizer = AnonymizerEngine()


def redact_sensitive_data(text):

    # Detect sensitive information
    results = analyze_text(text)

    # Replace detected information
    anonymized_result = anonymizer.anonymize(
        text=text,
        analyzer_results=results,
        operators={
            "DEFAULT": OperatorConfig(
                "replace",
                {"new_value": "[REDACTED]"}
            )
        }
    )

    return anonymized_result.text


# Test redaction
if __name__ == "__main__":

    sample_text = """
    Contact: alice@example.com
    Phone: +1 415 555 2671
    API_KEY: ABCDEFGHIJKLMNOP123456
    Password: TestPass123!
    """

    print("Original text:")
    print(sample_text)

    print("\nRedacted text:")
    print(redact_sensitive_data(sample_text))
