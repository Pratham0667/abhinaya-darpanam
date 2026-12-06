
import csv
from pathlib import Path

import numpy as np
from pgvector.psycopg2 import register_vector

from app.database.db_connection import get_connection


BASE_DIR = Path(__file__).resolve().parent

VALIDATION_FILE = (
    BASE_DIR / "dataset" / "splits" / "validation.csv"
)

OUTPUT_DIR = BASE_DIR / "dataset" / "analysis"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

THRESHOLDS = [
    round(value, 2)
    for value in np.arange(0.80, 1.00, 0.01)
]


def load_validation_data():
    samples = []

    with VALIDATION_FILE.open(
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
        raise RuntimeError("No training references found.")

    predicted_mudra = result[0]
    cosine_distance = float(result[1])

    # Cosine similarity for pgvector cosine distance.
    similarity_score = max(
        0.0,
        min(1.0, 1.0 - cosine_distance)
    )

    return predicted_mudra, similarity_score


def main():
    print("Loading validation samples...")

    samples = load_validation_data()

    print("Total validation samples:", len(samples))
    print("\nConnecting to Supabase...")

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

                predictions.append({
                    "actual": sample["actual"],
                    "predicted": predicted,
                    "score": score,
                    "correct": sample["actual"] == predicted
                })

                if index % 100 == 0:
                    print(
                        f"Processed {index}/{len(samples)} samples"
                    )

    finally:
        connection.close()

    # Save individual prediction scores
    predictions_path = (
        OUTPUT_DIR / "validation_confidence_scores.csv"
    )

    with predictions_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "actual_mudra",
            "predicted_mudra",
            "similarity_score",
            "correct"
        ])

        for item in predictions:
            writer.writerow([
                item["actual"],
                item["predicted"],
                f"{item['score']:.6f}",
                item["correct"]
            ])

    print("\n========== THRESHOLD ANALYSIS ==========")

    print(
        f"{'Threshold':<12}"
        f"{'Accepted':<12}"
        f"{'Coverage':<12}"
        f"{'Accepted Accuracy':<20}"
        f"{'Correct':<10}"
        f"{'Incorrect':<12}"
    )

    total = len(predictions)

    for threshold in THRESHOLDS:

        accepted = [
            item for item in predictions
            if item["score"] >= threshold
        ]

        correct = sum(
            item["correct"] for item in accepted
        )

        incorrect = len(accepted) - correct

        coverage = len(accepted) / total

        accepted_accuracy = (
            correct / len(accepted)
            if accepted else 0.0
        )

        print(
            f"{threshold:<12.2f}"
            f"{len(accepted):<12}"
            f"{coverage:<12.2%}"
            f"{accepted_accuracy:<20.2%}"
            f"{correct:<10}"
            f"{incorrect:<12}"
        )

    print("\n========================================")

    print(
        "\nIndividual confidence scores saved to:"
    )
    print(predictions_path)


if __name__ == "__main__":
    main()
