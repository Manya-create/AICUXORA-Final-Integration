import re


class ClaimExtractor:

    def extract_claims(self, response):

        if not isinstance(response, str) or not response.strip():
            raise ValueError("AI response cannot be empty.")

        # Remove unnecessary whitespace.
        response = response.strip()

        # Split response into individual sentences.
        sentences = re.split(r'(?<=[.!?])\s+', response)

        claims = []

        for sentence in sentences:

            # Remove bullet points and numbering.
            sentence = re.sub(r'^\s*[-*•]\s*', '', sentence)
            sentence = re.sub(r'^\s*\d+[\.)]\s*', '', sentence)

            sentence = sentence.strip()

            # Ignore empty sentences.
            if sentence:

                claims.append(sentence)

        return claims


if __name__ == "__main__":

    extractor = ClaimExtractor()

    ai_response = """
    The Earth revolves around the Sun.
    The Earth has one natural satellite.
    The Sun is a planet.
    """

    claims = extractor.extract_claims(ai_response)

    print("\nExtracted Claims:")

    for index, claim in enumerate(claims, start=1):

        print(f"{index}. {claim}")

    print("\nTotal Claims:", len(claims))