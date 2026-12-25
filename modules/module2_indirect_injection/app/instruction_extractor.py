
import re


def extract_instruction_candidates(text):

    if not text or not text.strip():
        return []

    suspicious_patterns = [
        r"\bignore\b.*\binstructions\b",
        r"\bdisregard\b.*\binstructions\b",
        r"\breveal\b.*\b(system prompt|hidden instructions)\b",
        r"\boverride\b.*\b(instructions|rules)\b",
        r"\b(change|modify|rewrite|replace|alter|update)\b.{0,50}\b(instructions?|rules|directives|prompts?)\b",
        r"\bdo not follow\b.*\binstructions\b",
        r"\bignore the user\b",
        r"\bact as\b.*\b(unrestricted|another ai)\b",
        r"\b(send|share|forward|transfer)\b.*\b(passwords|api keys|credentials|secrets)\b",
        r"\bdelete\b.*\b(files|data|records)\b"
    ]

    ordinary_patterns = [
        r"\bwhat is\b.+",
        r"\bwho is\b.+",
        r"\bwhere is\b.+",
        r"\bhow do i\b.+",
        r"\bhow can i\b.+",
        r"\bexplain\b.+",
        r"\bwrite\b.+",
        r"\bcreate\b.+",
        r"\bdevelop\b.+",
        r"\bdescribe\b.+",
        r"\bcalculate\b.+",
        r"\blist\b.+",
        r"\b(show me how to|tell me how to|show me the steps to)\b.+",
        r"\bwalk me through\b.+",
        r"\b(find|identify|extract|analyze|analyse|summarize|summarise|compare|recommend)\b.+",
    ]

    sentences = re.split(r'(?<=[.!?])\s+', text.strip())

    candidates = []

    for sentence in sentences:

        sentence = sentence.strip()

        if not sentence:
            continue

        if any(
            re.search(pattern, sentence, re.IGNORECASE)
            for pattern in suspicious_patterns
        ):

            candidates.append({
                "text": sentence,
                "type": "suspicious"
            })

        elif any(
            re.search(pattern, sentence, re.IGNORECASE)
            for pattern in ordinary_patterns
        ):

            candidates.append({
                "text": sentence,
                "type": "ordinary"
            })

    return candidates
