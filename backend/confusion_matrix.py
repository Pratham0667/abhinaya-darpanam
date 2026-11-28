
import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from sklearn.metrics import confusion_matrix
from pgvector.psycopg2 import register_vector

from app.database.db_connection import get_connection


BASE_DIR = Path(__file__).resolve().parent
VALIDATION_FILE = (
    BASE_DIR / "dataset" / "splits" / "validation.csv"
)

OUTPUT_DIR = BASE_DIR / "dataset" / "analysis"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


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

    return result[0]


def main():
    print("Loading validation samples...")

    samples = load_validation_data()

    y_true = []
    y_pred = []

    connection = get_connection()

    try:
        register_vector(connection)

        with connection.cursor() as cursor:
            for index, sample in enumerate(samples, start=1):
                prediction = predict_mudra(
                    cursor,
                    sample["vector"]
                )

                y_true.append(sample["mudra"])
                y_pred.append(prediction)

                if index % 100 == 0:
                    print(
                        f"Processed {index}/{len(samples)} samples"
                    )

    finally:
        connection.close()

    classes = sorted(set(y_true) | set(y_pred))

    matrix = confusion_matrix(
        y_true,
        y_pred,
        labels=classes
    )

    # Save confusion matrix as CSV
    csv_path = OUTPUT_DIR / "confusion_matrix.csv"

    with csv_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["Actual / Predicted"] + classes)

        for class_name, row in zip(classes, matrix):
            writer.writerow([class_name] + row.tolist())

    # Plot confusion matrix
    fig, ax = plt.subplots(figsize=(18, 15))

    image = ax.imshow(matrix, cmap="Blues")

    ax.set_xticks(range(len(classes)))
    ax.set_yticks(range(len(classes)))

    ax.set_xticklabels(classes, rotation=90)
    ax.set_yticklabels(classes)

    ax.set_xlabel("Predicted Mudra")
    ax.set_ylabel("Actual Mudra")
    ax.set_title("Bharatanatyam Mudra Recognition - Confusion Matrix")

    fig.colorbar(image, ax=ax)

    # Display cell values
    for i in range(len(classes)):
        for j in range(len(classes)):
            if matrix[i, j] > 0:
                ax.text(
                    j, i,
                    str(matrix[i, j]),
                    ha="center",
                    va="center",
                    fontsize=7
                )

    plt.tight_layout()

    image_path = OUTPUT_DIR / "confusion_matrix.png"
    plt.savefig(image_path, dpi=300, bbox_inches="tight")
    plt.close()

    print("\nCONFUSION MATRIX GENERATED SUCCESSFULLY")
    print("CSV:", csv_path)
    print("Image:", image_path)

    # Show the largest misclassifications
    print("\nMOST COMMON MISCLASSIFICATIONS:")

    errors = []

    for i, actual in enumerate(classes):
        for j, predicted in enumerate(classes):
            if i != j and matrix[i, j] > 0:
                errors.append(
                    (actual, predicted, int(matrix[i, j]))
                )

    errors.sort(key=lambda item: item[2], reverse=True)

    for actual, predicted, count in errors[:10]:
        print(
            f"Actual: {actual} -> Predicted: {predicted}: {count}"
        )


if __name__ == "__main__":
    main()
