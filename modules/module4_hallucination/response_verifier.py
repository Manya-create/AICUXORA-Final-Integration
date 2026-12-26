
import re
import json

if __package__:
    from .claim_extractor import ClaimExtractor
    from .nli_engine import GroundednessNLI
    from .pdf_processor import PDFProcessor
else:
    from claim_extractor import ClaimExtractor
    from nli_engine import GroundednessNLI
    from pdf_processor import PDFProcessor

from sentence_transformers import SentenceTransformer, util


ASTRONOMY_ENTITIES = [
    "earth", "mars", "jupiter", "saturn", "venus",
    "mercury", "uranus", "neptune", "moon", "sun"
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

        self.similarity_threshold = 0.25
        self.top_k = 3
        self.confidence_threshold = 0.70
        self.contradiction_similarity_threshold = 0.60

    def has_entity_overlap(self, claim, evidence):

        claim_lower = claim.lower()
        evidence_lower = evidence.lower()

        claim_entities = [
            entity for entity in ASTRONOMY_ENTITIES
            if re.search(
                r"\b" + re.escape(entity) + r"\b",
                claim_lower
            )
        ]

        evidence_entities = [
            entity for entity in ASTRONOMY_ENTITIES
            if re.search(
                r"\b" + re.escape(entity) + r"\b",
                evidence_lower
            )
        ]

        if claim_entities and evidence_entities:
            return bool(set(claim_entities) & set(evidence_entities))

        if claim_entities or evidence_entities:
            return False

        return True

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

    def verify_response(self, ai_response, reference_text):

        if not isinstance(ai_response, str) or not ai_response.strip():
            raise ValueError("AI response cannot be empty.")

        if not isinstance(reference_text, str):
            raise ValueError("Reference text must be a string.")

        claims = self.extractor.extract_claims(ai_response)

        evidence_sentences = re.split(
            r'(?<=[.!?])\s+',
            reference_text.strip()
        )

        evidence_sentences = [
            sentence.strip()
            for sentence in evidence_sentences
            if sentence.strip()
        ]

        results = []

        for claim in claims:

            retrieved_evidence = self.retrieve_evidence(
                claim,
                evidence_sentences
            )

            supported = []
            contradicted = []

            # Evaluate the claim against combined retrieved evidence.
            if retrieved_evidence:

                combined_evidence = " ".join(
                    item["evidence"]
                    for item in retrieved_evidence
                )

                combined_similarity = max(
                    item["similarity"]
                    for item in retrieved_evidence
                )

                nli_result = self.nli.classify_claim(
                    claim,
                    combined_evidence
                )

                nli_result["similarity"] = combined_similarity

                if (
                    nli_result["label"] == "SUPPORTED"
                    and nli_result["confidence"] >= self.confidence_threshold
                ):

                    supported.append(nli_result)

                elif (
                    nli_result["label"] == "CONTRADICTED"
                    and nli_result["confidence"] >= self.confidence_threshold
                    and combined_similarity >= self.contradiction_similarity_threshold
                    and self.has_entity_overlap(
                        claim,
                        combined_evidence
                    )
                ):

                    contradicted.append(nli_result)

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

    def verify_pdf(self, ai_response, pdf_path):

        print("\nExtracting text from PDF...")

        try:

            reference_text = self.pdf_processor.extract_text(
                pdf_path
            )

        except ValueError as error:

            if "No readable text found in the PDF" not in str(error):
                raise

            print(
                "PDF contains no extractable text. "
                "Verification skipped."
            )

            return {

                "module": "hallucination",
                "detected": False,
                "status": "not_evaluated",
                "risk_score": 0,

                "reason": (
                    "The PDF contains no extractable text. "
                    "It may be scanned or image-only; "
                    "OCR is not currently enabled."
                ),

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

    def generate_response(self, results):

        scores = self.calculate_scores(results)

        supported = scores["supported_claims"]
        unsupported = scores["unsupported_claims"]
        contradicted = scores["contradicted_claims"]
        conflicting = scores["conflicting_claims"]

        total_claims = len(results)

        if total_claims == 0:

            status = "invalid_input"

            reason = "No factual claims were extracted."

        elif conflicting > 0:

            status = "conflicting_evidence"

            reason = (
                "Conflicting evidence was found "
                "for one or more claims."
            )

        elif scores["groundedness_score"] is None:

            status = "not_verifiable"

            reason = (
                "There is insufficient relevant evidence "
                "to verify the claims."
            )

        elif (
            supported > 0
            and (unsupported > 0 or contradicted > 0)
        ) or (
            unsupported > 0 and contradicted > 0
        ):

            status = "mixed_issues"

            reason = (
                "The response contains a mixture of "
                "supported and problematic claims."
            )

        elif contradicted > 0:

            status = "contradicted_claims"

            reason = (
                "One or more claims contradict "
                "trusted reference information."
            )

        elif unsupported > 0:

            status = "unsupported_claims"

            reason = (
                "One or more claims are not supported "
                "by available evidence."
            )

        else:

            status = "grounded"

            reason = (
                "All verifiable claims are supported "
                "by trusted reference information."
            )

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

                "unverifiable_claims": (
                    scores["unverifiable_claims"]
                ),

                "groundedness_score": (
                    scores["groundedness_score"]
                ),

                "claims": results

            }

        }


if __name__ == "__main__":

    verifier = ResponseVerifier()

    reference = (
        "The Sun heats water in oceans, lakes, and rivers, "
        "causing evaporation. Plants also release water vapor "
        "through transpiration. Water vapor rises, cools, and "
        "condenses to form clouds. Water returns to Earth through "
        "precipitation, including rain and snow. This water "
        "replenishes rivers, lakes, and oceans, and the cycle continues."
    )

    response = (
        "Water evaporates from oceans, lakes, and plants, rising "
        "into the atmosphere where it cools and condenses into clouds. "
        "These clouds then release the water as rain, snow, or other "
        "forms of precipitation, returning it to the Earth's surface "
        "to restart the cycle."
    )

    print("\nRunning combined-evidence verification...")

    results = verifier.verify_response(
        response,
        reference
    )

    for result in results:

        print("\nCLAIM:", result["claim"])
        print("STATUS:", result["status"])
        print("RETRIEVED EVIDENCE:", result["retrieved_evidence"])
        print("SUPPORTING:", result["supporting_evidence"])
        print("CONTRADICTING:", result["contradicting_evidence"])

    print("\nFINAL RESULT:")

    print(
        json.dumps(
            verifier.generate_response(results),
            indent=4
        )
    )
