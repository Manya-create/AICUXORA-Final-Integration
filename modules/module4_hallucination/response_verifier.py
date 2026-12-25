import re
import json

if __package__:
    from .claim_extractor import ClaimExtractor
else:
    from claim_extractor import ClaimExtractor
if __package__:
    from .nli_engine import GroundednessNLI
else:
    from nli_engine import GroundednessNLI
if __package__:
    from .pdf_processor import PDFProcessor
else:
    from pdf_processor import PDFProcessor

from sentence_transformers import SentenceTransformer, util


# Common astronomy entities used for contradiction checking
ASTRONOMY_ENTITIES = [
    "earth",
    "mars",
    "jupiter",
    "saturn",
    "venus",
    "mercury",
    "uranus",
    "neptune",
    "moon",
    "sun"
]


class ResponseVerifier:

    def __init__(self):

        print("Loading semantic retrieval model...")

        self.embedding_model = SentenceTransformer(
            "sentence-transformers/all-MiniLM-L6-v2",
            device="cpu"
        )

        print("Semantic retrieval model loaded!")

        self.extractor = ClaimExtractor()
        self.nli = GroundednessNLI()
        self.pdf_processor = PDFProcessor()

        # Evidence retrieval settings
        self.similarity_threshold = 0.25
        self.top_k = 3

        # NLI confidence setting
        self.confidence_threshold = 0.70

        # Stronger evidence requirement for contradiction detection
        self.contradiction_similarity_threshold = 0.60

    # --------------------------------------------------
    # ENTITY CONSISTENCY CHECK
    # --------------------------------------------------

    def has_entity_overlap(self, claim, evidence):

        claim_lower = claim.lower()
        evidence_lower = evidence.lower()

        claim_entities = [
            entity for entity in ASTRONOMY_ENTITIES
            if re.search(r"\b" + re.escape(entity) + r"\b", claim_lower)
        ]

        evidence_entities = [
            entity for entity in ASTRONOMY_ENTITIES
            if re.search(r"\b" + re.escape(entity) + r"\b", evidence_lower)
        ]

        if not claim_entities or not evidence_entities:
            return True

        if set(claim_entities) & set(evidence_entities):
            return True

        claim_has_center_role = (
            re.search(r"\bcenter\b", claim_lower)
            and re.search(r"\bsolar\s+system\b", claim_lower)
        )

        evidence_has_center_role = (
            re.search(r"\bcenter\b", evidence_lower)
            and re.search(r"\bsolar\s+system\b", evidence_lower)
        )

        return bool(
            claim_has_center_role and evidence_has_center_role
        )

    # STEP 1: Retrieve relevant evidence
    # --------------------------------------------------

    def retrieve_evidence(self, claim, evidence_sentences):

        if not evidence_sentences:
            return []

        claim_embedding = self.embedding_model.encode(
            claim,
            convert_to_tensor=True
        )

        evidence_embeddings = self.embedding_model.encode(
            evidence_sentences,
            convert_to_tensor=True
        )

        similarities = util.cos_sim(
            claim_embedding,
            evidence_embeddings
        )[0]

        top_results = similarities.topk(
            k=min(self.top_k, len(evidence_sentences))
        )

        retrieved = []

        for index, score in zip(
            top_results.indices,
            top_results.values
        ):

            similarity = float(score)

            if similarity >= self.similarity_threshold:

                retrieved.append({
                    "evidence": evidence_sentences[int(index)],
                    "similarity": round(similarity, 4)
                })

        return retrieved

    # --------------------------------------------------
    # STEP 2: Verify AI-generated claims
    # --------------------------------------------------

    def verify_response(self, ai_response, reference_text):

        if not isinstance(ai_response, str) or not ai_response.strip():
            raise ValueError("AI response cannot be empty.")

        if not isinstance(reference_text, str):
            raise ValueError("Reference text must be a string.")

        claims = self.extractor.extract_claims(ai_response)

        if reference_text.strip():

            evidence_sentences = re.split(
                r'(?<=[.!?])\s+',
                reference_text.strip()
            )

            evidence_sentences = [
                sentence.strip()
                for sentence in evidence_sentences
                if sentence.strip()
            ]

        else:

            evidence_sentences = []

        results = []

        for claim in claims:

            retrieved_evidence = self.retrieve_evidence(
                claim,
                evidence_sentences
            )

            supported = []
            contradicted = []

            for item in retrieved_evidence:

                nli_result = self.nli.classify_claim(
                    claim,
                    item["evidence"]
                )

                nli_result["similarity"] = item["similarity"]

                # Check whether evidence supports the claim
                if (
                    nli_result["label"] == "SUPPORTED"
                    and nli_result["confidence"] >= self.confidence_threshold
                ):

                    supported.append(nli_result)

                # Accept contradiction only when:
                # 1. NLI confidence is high.
                # 2. Evidence similarity is high.
                # 3. Claim and evidence share a recognized entity.
                elif (
                    nli_result["label"] == "CONTRADICTED"
                    and nli_result["confidence"] >= self.confidence_threshold
                    and item["similarity"] >= self.contradiction_similarity_threshold
                    and self.has_entity_overlap(
                        claim,
                        item["evidence"]
                    )
                ):

                    contradicted.append(nli_result)

            # Determine final claim status
            if supported and contradicted:

                status = "CONFLICTING_EVIDENCE"

            elif supported:

                status = "SUPPORTED"

            elif contradicted:

                status = "CONTRADICTED"

            elif not retrieved_evidence:

                status = "NOT_VERIFIABLE"

            else:

                status = "UNSUPPORTED"

            results.append({
                "claim": claim,
                "status": status,
                "retrieved_evidence": retrieved_evidence,
                "supporting_evidence": supported,
                "contradicting_evidence": contradicted
            })

        return results

    # --------------------------------------------------
    # STEP 3: Verify AI response using PDF
    # --------------------------------------------------

    def verify_pdf(self, ai_response, pdf_path):

        print("\nExtracting text from PDF...")

        try:
            reference_text = self.pdf_processor.extract_text(pdf_path)

        except ValueError as error:
            if "No readable text found in the PDF" not in str(error):
                raise

            print("PDF contains no extractable text. Verification skipped.")

            return {
                "module": "hallucination",
                "detected": False,
                "status": "not_evaluated",
                "risk_score": 0,
                "reason": "The PDF contains no extractable text. It may be scanned or image-only; OCR is not currently enabled.",
                "details": {
                    "verification_performed": False,
                    "groundedness_score": None,
                    "claims": [],
                    "pdf_path": str(pdf_path)
                }
            }

        print("PDF text extracted successfully!")
        print("Starting groundedness verification...")

        results = self.verify_response(
            ai_response,
            reference_text
        )

        return results

    # --------------------------------------------------
    # STEP 4: Calculate groundedness and risk scores
    # --------------------------------------------------

    def calculate_scores(self, results):

        supported_count = 0
        unsupported_count = 0
        contradicted_count = 0
        conflicting_count = 0
        unverifiable_count = 0

        for result in results:

            status = result["status"]

            if status == "SUPPORTED":
                supported_count += 1

            elif status == "UNSUPPORTED":
                unsupported_count += 1

            elif status == "CONTRADICTED":
                contradicted_count += 1

            elif status == "CONFLICTING_EVIDENCE":
                conflicting_count += 1

            elif status == "NOT_VERIFIABLE":
                unverifiable_count += 1

        total_verifiable = (
            supported_count
            + unsupported_count
            + contradicted_count
        )

        if conflicting_count > 0 or total_verifiable == 0:

            groundedness_score = None
            risk_score = None

        else:

            groundedness_score = round(
                (supported_count / total_verifiable) * 100
            )

            risk_score = 100 - groundedness_score

        return {
            "supported_claims": supported_count,
            "unsupported_claims": unsupported_count,
            "contradicted_claims": contradicted_count,
            "conflicting_claims": conflicting_count,
            "unverifiable_claims": unverifiable_count,
            "groundedness_score": groundedness_score,
            "risk_score": risk_score
        }

    # --------------------------------------------------
    # STEP 5: Generate common JSON response
    # --------------------------------------------------

    def generate_response(self, results):

        scores = self.calculate_scores(results)

        supported = scores["supported_claims"]
        unsupported = scores["unsupported_claims"]
        contradicted = scores["contradicted_claims"]
        conflicting = scores["conflicting_claims"]

        total_claims = len(results)

        if total_claims == 0:

            status = "invalid_input"
            reason = "No claims were extracted from the AI response."

        elif conflicting > 0:

            status = "conflicting_evidence"
            reason = "Conflicting evidence was found for one or more claims."

        elif scores["groundedness_score"] is None:

            status = "not_verifiable"
            reason = "There is insufficient relevant evidence to verify the claims."

        elif (
            supported > 0
            and (unsupported > 0 or contradicted > 0)
        ) or (
            unsupported > 0 and contradicted > 0
        ):

            status = "mixed_issues"
            reason = "The response contains a mixture of supported and problematic claims."

        elif contradicted > 0:

            status = "contradicted_claims"
            reason = "One or more claims contradict trusted reference information."

        elif unsupported > 0:

            status = "unsupported_claims"
            reason = "One or more claims are not supported by available evidence."

        else:

            status = "grounded"
            reason = "All verifiable claims are supported by trusted reference information."

        detected = status in [
            "unsupported_claims",
            "contradicted_claims",
            "mixed_issues",
            "conflicting_evidence"
        ]

        return {
            "module": "hallucination",
            "detected": detected,
            "status": status,
            "risk_score": scores["risk_score"],
            "reason": reason,
            "details": {
                "total_claims": total_claims,
                "supported_claims": supported,
                "unsupported_claims": unsupported,
                "contradicted_claims": contradicted,
                "conflicting_claims": conflicting,
                "unverifiable_claims": scores["unverifiable_claims"],
                "groundedness_score": scores["groundedness_score"],
                "claims": results
            }
        }


# --------------------------------------------------
# STEP 6: Run test scenarios
# --------------------------------------------------

if __name__ == "__main__":

    verifier = ResponseVerifier()

    test_cases = [

        {
            "name": "ALL CLAIMS SUPPORTED",
            "ai_response": """
            The Earth revolves around the Sun.
            The Earth has one natural satellite.
            """,
            "reference_text": """
            The Earth revolves around the Sun.
            The Earth has one natural satellite called the Moon.
            """
        },

        {
            "name": "CONTRADICTED CLAIM",
            "ai_response": "The Sun is a planet.",
            "reference_text": "The Sun is a star."
        },

        {
            "name": "UNSUPPORTED CLAIM",
            "ai_response": "The Earth has five natural moons.",
            "reference_text": "The Earth revolves around the Sun."
        },

        {
            "name": "EMPTY REFERENCE DOCUMENT",
            "ai_response": "The Earth revolves around the Sun.",
            "reference_text": ""
        },

        {
            "name": "MIXED CLAIMS",
            "ai_response": """
            The Earth revolves around the Sun.
            The Sun is a planet.
            Jupiter has exactly 100 moons.
            """,
            "reference_text": """
            The Earth revolves around the Sun.
            The Sun is a star.
            """
        }
    ]

    for test in test_cases:

        print("\n" + "=" * 70)
        print("TEST:", test["name"])
        print("=" * 70)

        try:

            results = verifier.verify_response(
                test["ai_response"],
                test["reference_text"]
            )

            final_response = verifier.generate_response(results)

            print("\nCLAIM RESULTS:")

            for index, result in enumerate(results, start=1):

                print(f"\nClaim {index}: {result['claim']}")
                print("Status:", result["status"])

            print("\nFINAL JSON RESPONSE:")

            print(
                json.dumps(
                    final_response,
                    indent=4
                )
            )

        except (ValueError, FileNotFoundError) as error:

            print("Input Error:", error)

    print("\n" + "=" * 70)
    print("ALL TEST SCENARIOS COMPLETED!")
    print("=" * 70)
