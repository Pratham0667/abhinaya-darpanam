
import csv
from pathlib import Path

import numpy as np
from pgvector.psycopg2 import register_vector
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)

from app.database.db_connection import get_connection


BASE_DIR = Path(__file__).resolve().parent

TEST_FILE = BASE_DIR / "dataset" / "splits" / "test.csv"

OUTPUT_DIR = BASE_DIR / "dataset" / "analysis"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Frozen threshold selected using validation data.
CONFIDENCE_THRESHOLD = 0.99


def load_test_data():
    samples = []

    with TEST_FILE.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            vector = np.array(
                [
                    float(row[f"feature_{i}"])
                    for i in range(63)
                ],
                dtype=np.float64
            )

            samples.append({
                "actual": row["mudra"],
                "vector": vector
            })

    return samples


def predict_mudra(cursor, vector):
    cursor.execute(
        """
        SELECT
            m.name,
            MIN(rs.embedding <=> %s) AS best_distance
        FROM public.reference_samples AS rs
        JOIN public.mudras AS m
            ON m.id = rs.mudra_id
        WHERE rs.split = 'train'
        GROUP BY m.id, m.name
        ORDER BY best_distance
        LIMIT 1;
        """,
        (vector,)
    )

    result = cursor.fetchone()

    if result is None:
        raise RuntimeError("No training reference vectors found.")

    predicted_mudra = result[0]
    cosine_distance = float(result[1])

    similarity_score = max(
        0.0,
        min(1.0, 1.0 - cosine_distance)
    )

    return predicted_mudra, similarity_score


def main():
    print("Loading final test dataset...")

    samples = load_test_data()

    print("Total test samples:", len(samples))
    print("Frozen confidence threshold:", CONFIDENCE_THRESHOLD)

    predictions = []

    connection = get_connection()

    try:
        register_vector(connection)

        with connection.cursor() as cursor:
            for index, sample in enumerate(samples, start=1):

                predicted, score = predict_mudra(
                    cursor,
                    sample["vector"]
                )

                correct = predicted == sample["actual"]
                accepted = score >= CONFIDENCE_THRESHOLD

                predictions.append({
                    "actual": sample["actual"],
                    "predicted": predicted,
                    "score": score,
                    "correct": correct,
                    "accepted": accepted
                })

                if index % 100 == 0:
                    print(
                        f"Evaluated {index}/{len(samples)} samples"
                    )

    finally:
        connection.close()

    total = len(predictions)

    accepted_predictions = [
        item for item in predictions if item["accepted"]
    ]

    rejected_predictions = [
        item for item in predictions if not item["accepted"]
    ]

    correct_accepted = sum(
        item["correct"] for item in accepted_predictions
    )

    incorrect_accepted = (
        len(accepted_predictions) - correct_accepted
    )

    raw_correct = sum(
        item["correct"] for item in predictions
    )

    coverage = len(accepted_predictions) / total

    accepted_accuracy = (
        correct_accepted / len(accepted_predictions)
        if accepted_predictions else 0.0
    )

    overall_correct_rate = correct_accepted / total

    raw_accuracy = raw_correct / total

    accepted_actual = [
        item["actual"] for item in accepted_predictions
    ]

    accepted_predicted = [
        item["predicted"] for item in accepted_predictions
    ]
    labels = sorted({
        item["actual"] for item in predictions
    } | {
        item["predicted"] for item in predictions
    })

    accepted_macro_f1 = (
        f1_score(
            accepted_actual,
            accepted_predicted,
            average="macro",
            zero_division=0
        )
        if accepted_predictions else 0.0
    )

    # Save every test prediction.
    output_file = OUTPUT_DIR / "final_test_predictions.csv"

    with output_file.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "actual_mudra",
            "predicted_mudra",
            "similarity_score",
            "correct",
            "accepted"
        ])

        for item in predictions:
            writer.writerow([
                item["actual"],
                item["predicted"],
                f"{item['score']:.6f}",
                item["correct"],
                item["accepted"]
            ])

    matrix_file = OUTPUT_DIR / "final_test_confusion_matrix.csv"
    matrix = confusion_matrix(
        [item["actual"] for item in predictions],
        [item["predicted"] for item in predictions],
        labels=labels,
    )
    with matrix_file.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["Actual / Predicted", *labels])
        for label, row in zip(labels, matrix):
            writer.writerow([label, *row])

    print("\n========== FINAL TEST RESULTS ==========")

    print("Total test samples:", total)
    print(f"Raw Top-1 accuracy: {raw_accuracy:.4%}")
    print(f"Confidence threshold: {CONFIDENCE_THRESHOLD:.2f}")
    print(f"Accepted predictions: {len(accepted_predictions)}")
    print(f"Rejected predictions: {len(rejected_predictions)}")
    print(f"Coverage: {coverage:.4%}")
    print(f"Accepted prediction accuracy: {accepted_accuracy:.4%}")
    print(f"Correct accepted / total: {overall_correct_rate:.4%}")
    print(f"Incorrect accepted: {incorrect_accepted}")
    print(f"Accepted macro F1-score: {accepted_macro_f1:.4f}")

    if accepted_predictions:
        print("\n========== ACCEPTED PREDICTION REPORT ==========")

        print(
            classification_report(
                accepted_actual,
                accepted_predicted,
                zero_division=0
            )
        )

    print("===============================================")

    print("\nTest predictions saved to:")
    print(output_file)
    print("Final test confusion matrix saved to:")
    print(matrix_file)


if __name__ == "__main__":
    main()
