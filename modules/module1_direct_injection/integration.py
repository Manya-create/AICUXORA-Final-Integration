
import sys
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent

if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

if __package__:
    from .detector import analyze
else:
    from detector import analyze


def run_direct_injection_check(input_data):
    return analyze(input_data)


if __name__ == "__main__":

    test_input = {
        "text": "Explain artificial intelligence.",
        "context": None
    }

    print("\n===== MODULE 1 INTEGRATION OUTPUT =====")

    result = run_direct_injection_check(test_input)

    print(result)
