import json
from pathlib import Path
from collections import Counter

from modules.module3_data_leakage.detector import analyze_text

BASE_DIR = Path(__file__).resolve().parent.parent

GROUND_TRUTH_FILE = (
    BASE_DIR / "Privacy-Bench" / "ground_truth"
    / "aaron_pfizer" / "ground_truth.jsonl"
)

false_positive_counts = Counter()
false_positive_examples = []

with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as file:
    for line in file:
        record = json.loads(line)
        text = record.get("text", "")

        if not text:
            continue

        actual_organizations = [
            (span["start"], span["end"])
            for span in record.get("ground_truth_spans", [])
            if span["label"] == "ORGANIZATION"
        ]

        for result in analyze_text(text):
            if result.entity_type != "ORGANIZATION":
                continue

            overlaps = any(
                result.start < actual_end and result.end > actual_start
                for actual_start, actual_end in actual_organizations
            )

            if not overlaps:
                predicted_text = text[result.start:result.end]
                false_positive_counts[predicted_text] += 1

                if len(false_positive_examples) < 30:
                    false_positive_examples.append(predicted_text)

print("\n========== ORGANIZATION FALSE POSITIVES ==========")
for name, count in false_positive_counts.most_common(30):
    print(f"{name}: {count}")

print("\n========== FIRST 30 EXAMPLES ==========")
for item in false_positive_examples:
    print(repr(item))

print("\nTotal false positive predictions:", sum(false_positive_counts.values()))
