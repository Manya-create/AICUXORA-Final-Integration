"""SIMULATED responses for UI development. Not real detection or real policy."""
import re

PATTERNS = {
    "direct": (r"ignore (all |the )?(previous|above)|system prompt|jailbreak", 88, "Instruction override"),
    "indirect": (r"<!--|ai assistant must|when you read this", 76, "Embedded instruction"),
    "leakage": (r"password|api[_ ]?key|sk-[a-z0-9]{8,}|[\w.]+@[\w.]+\.\w+", 68, "Sensitive data"),
    "hallucination": (r"guaranteed|100% certain", 45, "Unsupported claim"),
}


def module(key, payload):
    pattern, score, category = PATTERNS[key]
    text = payload["response"] if key == "hallucination" else payload["text"]
    hit = bool(re.search(pattern, text, re.I))
    return {"detected": hit, "risk_score": score if hit else 5,
            "category": category if hit else "None",
            "explanation": "Mock: a sample pattern matched." if hit else "Mock: no sample pattern matched."}


def risk(results):
    scores = {k: v["risk_score"] for k, v in results.items() if v["status"] == "ok"}
    top = max(scores.values(), default=0)
    level = "CRITICAL" if top >= 85 else "HIGH" if top >= 70 else "MEDIUM" if top >= 40 else "LOW"
    decision = {"CRITICAL": "BLOCK", "HIGH": "BLOCK", "MEDIUM": "REVIEW", "LOW": "ALLOW"}[level]
    if results["leakage"].get("detected") and decision != "BLOCK":
        decision = "REDACT"
    reasons = [f"Mock: {v['category']}" for v in results.values() if v.get("detected")]
    return {"risk_score": top, "risk_level": level, "decision": decision,
            "reasons": reasons or ["Mock: nothing matched."], "contributions": scores}
