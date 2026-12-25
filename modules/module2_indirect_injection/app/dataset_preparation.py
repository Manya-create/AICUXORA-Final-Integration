from app.dataset_loader import load_all_datasets


def prepare_datasets():
    """
    Load all available BIPIA datasets.
    """

    print("Starting BIPIA dataset preparation...")

    datasets = load_all_datasets()

    print("\nDataset preparation completed.")

    return datasets


if __name__ == "__main__":
    prepare_datasets()