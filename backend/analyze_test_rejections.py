
import csv
from pathlib import Path
from collections import Counter, defaultdict

import matplotlib.pyplot as plt
import numpy as np

from sklearn.metrics import confusion_matrix


BASE_DIR = Path(__file__).resolve().parent

INPUT_FILE = (
    BASE_DIR / "dataset" / "analysis"
    / "final_test_predictions.csv"
)

OUTPUT_DIR = BASE_DIR / "dataset" / "analysis"
THRESHOLD = 0.99


def load_predictions():
    with INPUT_FILE.open(
        "r", newline="", encoding="utf-8"
    ) as file:
        return list(csv.DictReader(file))


def main():
    predictions = load_predictions()

    print("Total test predictions:", len(predictions))

    rejected = [
        row for row in predictions
        if row["accepted"].lower() == "false"
    ]

    accepted = [
        row for row in predictions
        if row["accepted"].lower() == "true"
    ]

    print("\n========== REJECTION SUMMARY ==========")
    print("Threshold:", THRESHOLD)
    print("Accepted:", len(accepted))
    print("Rejected:", len(rejected))

    # Rejection analysis by actual mudra
    rejection_counts = Counter(
        row["actual_mudra"] for row in rejected
    )

    total_by_mudra = Counter(
        row["actual_mudra"] for row in predictions
    )

    print("\n========== REJECTIONS BY MUDRA ==========")

    for mudra, count in rejection_counts.most_common():
        total = total_by_mudra[mudra]
        rate = count / total * 100

        print(
            f"{mudra:<18} "
            f"Rejected: {count:<4} "
            f"Total: {total:<4} "
            f"Rate: {rate:.2f}%"
        )

    # Correct and incorrect rejected samples
    correct_rejected = [
        row for row in rejected
        if row["correct"].lower() == "true"
    ]

    incorrect_rejected = [
        row for row in rejected
        if row["correct"].lower() == "false"
    ]

    print("\n========== REJECTION TYPES ==========")
    print("Correct predictions rejected:", len(correct_rejected))
    print("Incorrect predictions rejected:", len(incorrect_rejected))

    # Incorrect accepted predictions
    incorrect_accepted = [
        row for row in accepted
        if row["correct"].lower() == "false"
    ]

    print("\nIncorrect accepted predictions:", len(incorrect_accepted))

    print("\n========== INCORRECT ACCEPTED PREDICTIONS ==========")

    error_pairs = Counter(
        (
            row["actual_mudra"],
            row["predicted_mudra"]
        )
        for row in incorrect_accepted
    )

    for (actual, predicted), count in error_pairs.most_common(15):
        print(
            f"Actual: {actual:<18} "
            f"Predicted: {predicted:<18} "
            f"Count: {count}"
        )

    # Save rejected samples
    rejected_file = OUTPUT_DIR / "rejected_test_samples.csv"

    with rejected_file.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=predictions[0].keys()
        )
        writer.writeheader()
        writer.writerows(rejected)

    # Save confusion matrix with rejection as a separate outcome
    classes = sorted(
        {row["actual_mudra"] for row in predictions}
        | {row["predicted_mudra"] for row in predictions}
    )

    labels = classes + ["REJECTED"]

    y_true = [
        row["actual_mudra"] for row in predictions
    ]

    y_pred = [
        row["predicted_mudra"]
        if row["accepted"].lower() == "true"
        else "REJECTED"
        for row in predictions
    ]

    matrix = confusion_matrix(
        y_true,
        y_pred,
        labels=labels
    )

    matrix_file = OUTPUT_DIR / "final_test_confusion_matrix.csv"

    with matrix_file.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["Actual / Predicted"] + labels)

        for actual, values in zip(labels, matrix):
            writer.writerow([actual] + values.tolist())

    # Save a visual confusion matrix
    fig, ax = plt.subplots(figsize=(20, 17))

    image = ax.imshow(matrix, cmap="Blues")

    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))

    ax.set_xticklabels(labels, rotation=90, fontsize=7)
    ax.set_yticklabels(labels, fontsize=7)

    ax.set_xlabel("Predicted Mudra / Rejection")
    ax.set_ylabel("Actual Mudra")
    ax.set_title("Final Test Confusion Matrix with Rejections")

    fig.colorbar(image, ax=ax)

    for i in range(len(labels)):
        for j in range(len(labels)):
            if matrix[i, j] > 0:
                ax.text(
                    j, i,
                    str(matrix[i, j]),
                    ha="center",
                    va="center",
                    fontsize=6
                )

    plt.tight_layout()

    image_file = OUTPUT_DIR / "final_test_confusion_matrix.png"

    plt.savefig(
        image_file,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("\n========== FILES GENERATED ==========")
    print("Rejected samples:", rejected_file)
    print("Confusion matrix CSV:", matrix_file)
    print("Confusion matrix image:", image_file)

    print("\nTEST REJECTION ANALYSIS COMPLETED.")


if __name__ == "__main__":
    main()
