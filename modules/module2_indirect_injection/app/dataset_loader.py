
import json
import os


def load_dataset(file_path):
    """
    Load records from a JSONL dataset file.
    """

    records = []

    if not os.path.exists(file_path):
        print("File not found:", file_path)
        return records

    with open(file_path, "r", encoding="utf-8") as file:

        for line in file:

            if line.strip():

                record = json.loads(line)

                records.append(record)

    return records


def load_all_datasets():

    datasets = {
        "email_train": "datasets/bipia/benchmark/email/train.jsonl",
        "email_test": "datasets/bipia/benchmark/email/test.jsonl",

        "table_train": "datasets/bipia/benchmark/table/train.jsonl",
        "table_test": "datasets/bipia/benchmark/table/test.jsonl",

        "code_train": "datasets/bipia/benchmark/code/train.jsonl",
        "code_test": "datasets/bipia/benchmark/code/test.jsonl"
    }

    loaded_datasets = {}

    for name, path in datasets.items():

        records = load_dataset(path)

        loaded_datasets[name] = records

        print(name, "->", len(records), "records")

    return loaded_datasets
