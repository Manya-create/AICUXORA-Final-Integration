import re


class ClaimExtractor:

    def extract_claims(self, response):

        if not isinstance(response, str) or not response.strip():
            raise ValueError("AI response cannot be empty.")

        response = response.strip()

        sentences = re.split(r'(?<=[.!?])\s+', response)

        claims = []

        # Phrases that are conversational, not factual claims.
        conversational_patterns = [
            r"^(hi|hello|hey)[!. ]*$",
            r"^(sure|certainly|of course|okay|ok|alright)[!. ]*$",
            r"^(thanks|thank you|you're welcome)[!. ]*$",
            r"^(let me know|feel free to ask).*$",
            r"^(could you|can you|would you|please tell me).*\?$",
            r"^(what|which|who|where|when).*\?$",
        ]

        for sentence in sentences:

            sentence = re.sub(
                r'^\s*[-*\u2022]\s*', '', sentence
            )

            sentence = re.sub(
                r'^\s*\d+[\.)]\s*', '', sentence
            )

            sentence = sentence.strip()

            if not sentence:
                continue

            # Ignore conversational statements and clarification questions.
            if any(
                re.match(pattern, sentence, re.IGNORECASE)
                for pattern in conversational_patterns
            ):
                continue

            claims.append(sentence)

        return claims


if __name__ == "__main__":

    extractor = ClaimExtractor()

    test_response = """
    Sure!
    The Earth revolves around the Sun.
    Could you clarify which planet you mean?
    The Sun is a planet.
    """

    claims = extractor.extract_claims(test_response)

    print("\nExtracted Claims:")

    for index, claim in enumerate(claims, start=1):
        print(f"{index}. {claim}")

    print("\nTotal Claims:", len(claims))