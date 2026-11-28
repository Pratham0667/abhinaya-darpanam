
import csv
from pathlib import Path
from collections import defaultdict

import numpy as np

from app.database.vector_store import get_reference_vectors
from app.services.feedback_generator import (
    FINGER_LANDMARKS,
    load_feedback_thresholds,
    calculate_finger_deviation,
)

PROJECT_ROOT = Path(__file__).resolve().parent

TEST_FILE = PROJECT_ROOT / "dataset" / "splits" / "test.csv"

OUTPUT_FILE = (
    PROJECT_ROOT
    / "dataset"
    / "analysis"
    / "feedback_test_results.csv"
)

FINGERS = list(FINGER_LANDMARKS.keys())


def main():
    # Step 1: Load untouched test dataset
    print("Loading test dataset...")

    with open(TEST_FILE, "r", newline="", encoding="utf-8") as file:
        test_rows = list(csv.DictReader(file))

    print(f"Test samples: {len(test_rows)}")

    # Step 2: Load thresholds calibrated using training data
    print("Loading fixed training thresholds...")

    thresholds = load_feedback_thresholds()

    # Step 3: Prepare reference poses using training vectors
    representative_cache = {}

    print("Preparing training reference poses...")

    mudra_names = sorted({row["mudra"] for row in test_rows})

    for mudra_name in mudra_names:
        vectors = get_reference_vectors(mudra_name)

        if not vectors:
            raise ValueError(
                f"No training reference vectors found for {mudra_name}"
            )

        reference_matrix = np.asarray(vectors, dtype=np.float64)

        if reference_matrix.ndim != 2 or reference_matrix.shape[1] != 63:
            raise ValueError(
                f"Invalid reference vector shape for {mudra_name}: "
                f"{reference_matrix.shape}"
            )

        representative_cache[mudra_name] = np.median(
            reference_matrix.reshape(-1, 21, 3),
            axis=0
        )

    # Step 4: Evaluate feedback on test samples
    print("Evaluating feedback on test samples...")

    summary = defaultdict(lambda: {"flagged": 0, "total": 0})
    output_rows = []

    for row in test_rows:
        mudra_name = row["mudra"]

        user_points = np.array(
            [float(row[f"feature_{i}"]) for i in range(63)],
            dtype=np.float64
        ).reshape(21, 3)

        reference_points = representative_cache[mudra_name]

        for finger, indices in FINGER_LANDMARKS.items():

            deviation = calculate_finger_deviation(
                user_points,
                reference_points,
                indices
            )

            threshold = thresholds.get((mudra_name, finger))

            if threshold is None:
                raise ValueError(
                    f"Missing threshold for {mudra_name} - {finger}"
                )

            status = (
                "needs_adjustment"
                if deviation > threshold
                else "close"
            )

            summary[finger]["total"] += 1

            if status == "needs_adjustment":
                summary[finger]["flagged"] += 1

            output_rows.append({
                "mudra": mudra_name,
                "filename": row["filename"],
                "finger": finger,
                "deviation": deviation,
                "threshold": threshold,
                "status": status,
            })

    # Step 5: Save detailed results
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "mudra",
                "filename",
                "finger",
                "deviation",
                "threshold",
                "status",
            ]
        )

        writer.writeheader()
        writer.writerows(output_rows)

    # Step 6: Print summary
    print("\n========== TEST FEEDBACK RESULTS ==========")

    for finger in FINGERS:
        flagged = summary[finger]["flagged"]
        total = summary[finger]["total"]

        percentage = (
            flagged / total * 100
            if total > 0
            else 0
        )

        print(
            f"{finger.upper()}: {flagged}/{total} "
            f"= {percentage:.2f}% flagged"
        )

    print("\nTotal test samples:", len(test_rows))
    print("Total feedback records:", len(output_rows))
    print("Results saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
