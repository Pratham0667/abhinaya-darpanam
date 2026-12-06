
import csv
from pathlib import Path

import numpy as np
from sklearn.model_selection import train_test_split


# Project paths
BACKEND_DIR = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    BACKEND_DIR
    / "dataset"
    / "processed_landmarks"
    / "landmarks.csv"
)

OUTPUT_DIR = BACKEND_DIR / "dataset" / "splits"

RANDOM_STATE = 42


def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {INPUT_FILE}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading landmark dataset...")

    with INPUT_FILE.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames
        rows = list(reader)

    if not rows:
        raise ValueError("The dataset is empty.")

    labels = np.array([row["mudra"] for row in rows])

    # First split: 70% training, 30% remaining
    train_rows, remaining_rows = train_test_split(
        rows,
        test_size=0.30,
        random_state=RANDOM_STATE,
        stratify=labels
    )

    remaining_labels = np.array(
        [row["mudra"] for row in remaining_rows]
    )

    # Second split: 15% validation, 15% testing
    validation_rows, test_rows = train_test_split(
        remaining_rows,
        test_size=0.50,
        random_state=RANDOM_STATE,
        stratify=remaining_labels
    )

    datasets = {
        "train.csv": train_rows,
        "validation.csv": validation_rows,
        "test.csv": test_rows
    }

    print("\nSaving dataset splits...")

    for filename, dataset_rows in datasets.items():

        output_file = OUTPUT_DIR / filename

        with output_file.open(
            "w", newline="", encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames
            )
            writer.writeheader()
            writer.writerows(dataset_rows)

        print(
            f"{filename}: {len(dataset_rows)} records"
        )

    print("\nCLASS DISTRIBUTION CHECK")
    print("-" * 45)

    for filename, dataset_rows in datasets.items():

        class_counts = {}

        for row in dataset_rows:
            label = row["mudra"]
            class_counts[label] = (
                class_counts.get(label, 0) + 1
            )

        print(
            f"{filename}: "
            f"{len(class_counts)} classes"
        )

    print("\n" + "=" * 45)
    print("DATASET SPLITTING COMPLETED")
    print(f"Output folder: {OUTPUT_DIR}")
    print("=" * 45)


if __name__ == "__main__":
    main()
