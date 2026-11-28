
import csv
from pathlib import Path
from collections import Counter

import numpy as np
import matplotlib.pyplot as plt


# Backend directory
BACKEND_DIR = Path(__file__).resolve().parents[1]

# Input CSV
CSV_FILE = (
    BACKEND_DIR
    / "dataset"
    / "processed_landmarks"
    / "landmarks.csv"
)

# Report output directory
OUTPUT_DIR = BACKEND_DIR / "dataset" / "analysis"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():

    if not CSV_FILE.exists():
        raise FileNotFoundError(
            f"Landmark CSV not found: {CSV_FILE}"
        )

    print("Starting dataset analysis...")
    print("-" * 50)

    class_counts = Counter()
    feature_values = []
    total_records = 0

    with CSV_FILE.open(
        "r",
        newline="",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        expected_features = [
            f"feature_{i}" for i in range(63)
        ]

        for row in reader:

            total_records += 1
            class_counts[row["mudra"]] += 1

            vector = [
                float(row[column])
                for column in expected_features
            ]

            feature_values.append(vector)

    features = np.asarray(feature_values, dtype=np.float64)

    # Basic statistics
    total_classes = len(class_counts)
    minimum_samples = min(class_counts.values())
    maximum_samples = max(class_counts.values())
    average_samples = np.mean(list(class_counts.values()))

    print("\nDATASET SUMMARY")
    print("-" * 50)

    print(f"Total records: {total_records}")
    print(f"Total classes: {total_classes}")
    print(f"Feature dimensions: {features.shape[1]}")
    print(f"Minimum samples per class: {minimum_samples}")
    print(f"Maximum samples per class: {maximum_samples}")
    print(f"Average samples per class: {average_samples:.2f}")

    print("\nCLASS DISTRIBUTION")
    print("-" * 50)

    for label, count in sorted(class_counts.items()):
        print(f"{label}: {count}")

    # Feature validation
    print("\nFEATURE QUALITY")
    print("-" * 50)

    print(
        "All values finite:",
        np.isfinite(features).all()
    )

    print(
        "Feature matrix shape:",
        features.shape
    )

    print(
        "Minimum feature value:",
        features.min()
    )

    print(
        "Maximum feature value:",
        features.max()
    )

    print(
        "Wrist coordinates zero:",
        np.allclose(features[:, :3], 0)
    )

    # Save class distribution CSV
    report_file = OUTPUT_DIR / "class_distribution.csv"

    with report_file.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow(["Mudra", "Image_Count"])

        for label, count in sorted(class_counts.items()):
            writer.writerow([label, count])

    print(f"\nClass report saved: {report_file}")

    # Generate class distribution chart
    labels = sorted(class_counts.keys())
    counts = [class_counts[label] for label in labels]

    plt.figure(figsize=(16, 8))

    plt.bar(labels, counts)

    plt.title("Bharatanatyam Mudra Dataset Distribution")
    plt.xlabel("Mudra Classes")
    plt.ylabel("Number of Processed Images")

    plt.xticks(rotation=65, ha="right")
    plt.tight_layout()

    chart_file = OUTPUT_DIR / "class_distribution.png"

    plt.savefig(chart_file, dpi=300)
    plt.close()

    print(f"Distribution chart saved: {chart_file}")

    print("\n" + "=" * 50)
    print("DATASET ANALYSIS COMPLETED")
    print("=" * 50)


if __name__ == "__main__":
    main()
