
import csv
from pathlib import Path

import numpy as np
from pgvector.psycopg2 import register_vector
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
)

from app.database.db_connection import get_connection


BASE_DIR = Path(__file__).resolve().parent
VALIDATION_FILE = (
    BASE_DIR / "dataset" / "splits" / "validation.csv"
)


def load_validation_data():
    samples = []

    with VALIDATION_FILE.open(
        "r", newline="", encoding="utf-8"
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            vector = np.array(
                [float(row[f"feature_{i}"]) for i in range(63)],
                dtype=np.float64
            )

            samples.append({
                "mudra": row["mudra"],
                "vector": vector
            })

    return samples


def predict_top_three(cursor, vector):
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
        LIMIT 3;
        """,
        (vector,)
    )

    return [row[0] for row in cursor.fetchall()]


def main():
    print("Loading validation dataset...")

    samples = load_validation_data()

    print("Validation samples:", len(samples))
    print("\nConnecting to Supabase...")

    connection = get_connection()

    y_true = []
    y_pred = []
    top3_correct = 0

    try:
        register_vector(connection)

        with connection.cursor() as cursor:
            for index, sample in enumerate(samples, start=1):
                actual_mudra = sample["mudra"]

                predictions = predict_top_three(
                    cursor,
                    sample["vector"]
                )

                if not predictions:
                    raise RuntimeError(
                        "No training references found."
                    )

                predicted_mudra = predictions[0]

                y_true.append(actual_mudra)
                y_pred.append(predicted_mudra)

                if actual_mudra in predictions:
                    top3_correct += 1

                if index % 100 == 0:
                    print(
                        f"Evaluated {index}/{len(samples)} samples"
                    )

        top1_accuracy = accuracy_score(y_true, y_pred)
        top3_accuracy = top3_correct / len(samples)
        macro_f1 = f1_score(
            y_true,
            y_pred,
            average="macro",
            zero_division=0
        )

        print("\n========== VALIDATION RESULTS ==========")

        print(f"Total samples: {len(samples)}")
        print(f"Top-1 Accuracy: {top1_accuracy:.4f}")
        print(f"Top-3 Accuracy: {top3_accuracy:.4f}")
        print(f"Macro F1-score: {macro_f1:.4f}")

        print("\n========== PER-CLASS REPORT ==========")

        print(
            classification_report(
                y_true,
                y_pred,
                zero_division=0
            )
        )

        print("=======================================")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
