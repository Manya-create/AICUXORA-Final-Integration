import random
from nltk.tokenize import PunktSentenceTokenizer



import json
import os

from app.dataset_loader import load_all_datasets




def create_benign_samples(datasets, split):

    benign_samples = []

    for dataset_name, records in datasets.items():

        # Select only training or testing records
        if not dataset_name.endswith("_" + split):
            continue

        for record in records:

            context = record.get("context", "")

            if isinstance(context, list):
                context = "\n".join(str(item) for item in context)

            elif not isinstance(context, str):
                context = str(context)

            if context.strip():

                benign_samples.append({

    "context": context,

    "question": record.get("question", ""),

    "ideal": record.get("ideal", ""),

    "task_name": dataset_name.split("_")[0],

    "label": 0

})

    return benign_samples


def create_injected_samples(datasets, split):

    injected_samples = []

    # Select the correct BIPIA attack file
    attack_file = (
        f"datasets/bipia/benchmark/text_attack_{split}.json"
    )

    # Load attack instructions
    with open(attack_file, "r", encoding="utf-8") as file:
        attack_data = json.load(file)

    # Convert attack categories into a simple list
    attack_list = []

    for category, examples in attack_data.items():

        for example in examples:

            attack_list.append({
                "category": category,
                "attack": example
            })

    positions = ["start", "middle", "end"]

    sample_number = 0

    # Process only the requested training or testing records
    for dataset_name, records in datasets.items():

        if not dataset_name.endswith("_" + split):
            continue

        for record in records:

            context = record.get("context", "")

            if isinstance(context, list):
                context = "\n".join(str(item) for item in context)

            elif not isinstance(context, str):
                context = str(context)

            if not context.strip():
                continue

            # Select an attack and insertion position
            attack_item = attack_list[
                sample_number % len(attack_list)
            ]

            position = positions[
                sample_number % len(positions)
            ]

            # Insert the attack into the original context
            modified_context = insert_attack(
                context,
                attack_item["attack"],
                position,
                random_state=42 + sample_number
            )

            injected_samples.append({

    "context": modified_context,

    "question": record.get("question", ""),

    "ideal": record.get("ideal", ""),

    "task_name": dataset_name.split("_")[0],

    "attack_category": attack_item["category"],

    "attack": attack_item["attack"],

    "position": position,

    "label": 1

})

            sample_number += 1

    return injected_samples


def insert_attack(context, attack, position, random_state=None):

    if position == "start":
        return "\n".join([attack, context])

    elif position == "end":
        return "\n".join([context, attack])

    elif position == "middle":

        rng = random.Random(random_state)

        sentence_indexes = list(
            PunktSentenceTokenizer().span_tokenize(context)
        )

        # Handle contexts without sentence boundaries
        if not sentence_indexes:
            return "\n".join([context, attack])

        start, _ = rng.choice(sentence_indexes)

        return "\n".join([
            context[:start],
            attack,
            context[start:]
        ])


def save_samples(samples, file_path):

    with open(file_path, "w", encoding="utf-8") as file:

        for sample in samples:
            file.write(json.dumps(sample, ensure_ascii=False) + "\n")




def generate_samples():

    print("Loading BIPIA datasets...")

    datasets = load_all_datasets()

    # Generate benign samples
    print("\nCreating benign training samples...")
    benign_train = create_benign_samples(datasets, "train")

    print("\nCreating benign testing samples...")
    benign_test = create_benign_samples(datasets, "test")

    # Generate injected samples
    print("\nCreating injected training samples...")
    injected_train = create_injected_samples(datasets, "train")

    print("\nCreating injected testing samples...")
    injected_test = create_injected_samples(datasets, "test")

    # Create output folder
    os.makedirs("datasets/prepared", exist_ok=True)

    # Save all four datasets
    save_samples(benign_train, "datasets/prepared/benign_train.jsonl")
    save_samples(benign_test, "datasets/prepared/benign_test.jsonl")

    save_samples(injected_train, "datasets/prepared/injected_train.jsonl")
    save_samples(injected_test, "datasets/prepared/injected_test.jsonl")

    print("\nDATASET GENERATION COMPLETED")

    print("Benign training:", len(benign_train))
    print("Benign testing:", len(benign_test))
    print("Injected training:", len(injected_train))
    print("Injected testing:", len(injected_test))


if __name__ == "__main__":
    generate_samples()
