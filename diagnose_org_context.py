import json
from pathlib import Path
from collections import Counter, defaultdict

from modules.module3_data_leakage.detector import analyze_text

GT_FILE = (
    Path(__file__).resolve().parent.parent
    / "Privacy-Bench" / "ground_truth"
    / "aaron_pfizer" / "ground_truth.jsonl"
)

counts = Counter()
examples = defaultdict(list)

with open(GT_FILE, encoding="utf-8") as f:
    for line in f:
        record = json.loads(line)
        text = record.get("text", "")

        if not text:
            continue

        actual = [
            (s["start"], s["end"])
            for s in record.get("ground_truth_spans", [])
            if s["label"] == "ORGANIZATION"
        ]

        for r in analyze_text(text):
            if r.entity_type != "ORGANIZATION":
                continue

            if any(r.start < end and r.end > start for start, end in actual):
                continue

            value = text[r.start:r.end].strip()
            counts[value] += 1

            if len(examples[value]) < 2:
                left = max(0, r.start - 100)
                right = min(len(text), r.end + 100)
                examples[value].append(text[left:right].replace("\n", " "))

print("========== TOP ORGANIZATION FALSE POSITIVE CONTEXTS ==========")

for value, count in counts.most_common(20):
    print(f"\n{value!r} — {count} occurrences")
    for context in examples[value]:
        print("  CONTEXT:", context)
