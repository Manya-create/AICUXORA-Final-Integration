from sentence_transformers import CrossEncoder


class GroundednessNLI:

    def __init__(self):

        self.model_name = "cross-encoder/nli-deberta-v3-base"

        print("Loading NLI model...")

        self.model = CrossEncoder(
            self.model_name,
            device="cpu"
        )

        self.label_mapping = self.model.model.config.id2label

        print("NLI model loaded successfully!")
        print("Labels:", self.label_mapping)

        self.label_ids = {}

        for index, label in self.label_mapping.items():

            label = label.lower()

            if "entail" in label:
                self.label_ids["SUPPORTED"] = int(index)

            elif "contrad" in label:
                self.label_ids["CONTRADICTED"] = int(index)

            elif "neutral" in label:
                self.label_ids["UNSUPPORTED"] = int(index)

        if len(self.label_ids) != 3:

            raise ValueError(
                "Could not identify all three NLI labels."
            )

    def classify_claim(self, claim, evidence):

        if not isinstance(claim, str) or not claim.strip():
            raise ValueError("Claim cannot be empty.")

        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError("Evidence cannot be empty.")

        claim = claim.strip()
        evidence = evidence.strip()

        prediction = self.model.predict(
            [(evidence, claim)],
            apply_softmax=True
        )

        probabilities = prediction[0]

        predicted_index = int(probabilities.argmax())

        predicted_label = next(
            label
            for label, index in self.label_ids.items()
            if index == predicted_index
        )

        confidence = float(probabilities[predicted_index])

        return {
            "claim": claim,
            "evidence": evidence,
            "label": predicted_label,
            "confidence": round(confidence, 4)
        }


if __name__ == "__main__":

    nli = GroundednessNLI()

    test_cases = [

        {
            "name": "SUPPORTED TEST",
            "evidence": "The Earth revolves around the Sun.",
            "claim": "The Earth revolves around the Sun."
        },

        {
            "name": "DIRECT CONTRADICTION TEST",
            "evidence": "The Sun is a star.",
            "claim": "The Sun is a planet."
        },

        {
            "name": "UNSUPPORTED TEST",
            "evidence": "The Earth revolves around the Sun.",
            "claim": "The Earth has two natural moons."
        },

        {
            "name": "MOON CHEESE TEST",
            "evidence": "The Earth has one natural satellite called the Moon.",
            "claim": "The Moon is made of cheese."
        },

        {
            "name": "UNRELATED EVIDENCE TEST",
            "evidence": "The solar system contains eight planets.",
            "claim": "The Moon is made of cheese."
        }

    ]

    for test in test_cases:

        print("\n" + "=" * 55)

        print(test["name"])

        result = nli.classify_claim(
            test["claim"],
            test["evidence"]
        )

        print("\nClaim:", result["claim"])
        print("Evidence:", result["evidence"])
        print("Predicted Label:", result["label"])
        print("Confidence:", result["confidence"])

    print("\n" + "=" * 55)
    print("All diagnostic tests completed!")