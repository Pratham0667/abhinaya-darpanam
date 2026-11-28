
import csv
import numpy as np

from collections import defaultdict
from pathlib import Path

from app.database.vector_store import get_reference_vectors
from app.services.feedback_generator import (
    FINGER_LANDMARKS,
    load_feedback_thresholds,
    calculate_finger_deviation
)


VALIDATION_PATH = Path("dataset/splits/validation.csv")

OUTPUT_PATH = Path(
    "dataset/analysis/feedback_validation_results.csv"
)

FEATURE_COLUMNS = [f"feature_{i}" for i in range(63)]


def load_validation_dataset():
    """Load all validation samples."""

    samples = []

    with open(
        VALIDATION_PATH,
        "r",
        newline="",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:
            features = np.asarray(
                [float(row[column]) for column in FEATURE_COLUMNS],
                dtype=np.float64
            )

            samples.append({
                "mudra": row["mudra"],
                "landmarks": features.reshape(21, 3)
            })

    return samples


def main():

    print("Loading validation dataset...")

    validation_samples = load_validation_dataset()

    print("Loading calibrated thresholds...")

    thresholds = load_feedback_thresholds()

    # Group validation samples by mudra.
    samples_by_mudra = defaultdict(list)

    for sample in validation_samples:
        samples_by_mudra[sample["mudra"]].append(
            sample["landmarks"]
        )

    # Cache representative reference landmarks.
    reference_cache = {}

    print("\nRetrieving reference vectors for all mudras...")

    for mudra in sorted(samples_by_mudra):

        vectors = get_reference_vectors(mudra)

        if not vectors:
            print(f"WARNING: No reference vectors for {mudra}")
            continue

        reference_points = np.asarray(
            vectors,
            dtype=np.float64
        ).reshape(-1, 21, 3)

        reference_cache[mudra] = np.median(
            reference_points,
            axis=0
        )

        print(
            f"{mudra}: {len(vectors)} reference vectors loaded"
        )

    # Evaluate every validation sample.
    results = defaultdict(list)

    missing_references = []

    for mudra, mudra_samples in samples_by_mudra.items():

        if mudra not in reference_cache:
            missing_references.append(mudra)
            continue

        representative = reference_cache[mudra]

        for user_points in mudra_samples:

            for finger, indices in FINGER_LANDMARKS.items():

                threshold_key = (mudra, finger)

                if threshold_key not in thresholds:
                    raise ValueError(
                        f"Missing threshold: {mudra} - {finger}"
                    )

                threshold = thresholds[threshold_key]

                deviation = calculate_finger_deviation(
                    user_points,
                    representative,
                    indices
                )

                flagged = deviation > threshold

                results[(mudra, finger)].append({
                    "deviation": deviation,
                    "threshold": threshold,
                    "flagged": flagged
                })

    # Create detailed CSV report.
    report_rows = []

    print("\n========== 28-MUDRA FEEDBACK EVALUATION ==========")

    for mudra in sorted(samples_by_mudra):

        if mudra not in reference_cache:
            continue

        print(f"\nMUDRA: {mudra}")

        for finger in FINGER_LANDMARKS:

            entries = results[(mudra, finger)]

            total = len(entries)

            flagged = sum(
                item["flagged"] for item in entries
            )

            percentage = (
                flagged / total * 100 if total else 0
            )

            average_deviation = (
                np.mean([item["deviation"] for item in entries])
                if total else 0
            )

            print(
                f"{finger.upper():<8} "
                f"Flagged: {flagged}/{total} "
                f"({percentage:.2f}%)"
            )

            report_rows.append({
                "mudra": mudra,
                "finger": finger,
                "validation_samples": total,
                "flagged_samples": flagged,
                "flagged_percentage": round(percentage, 2),
                "average_deviation": round(
                    float(average_deviation), 6
                )
            })

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_PATH,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        fieldnames = [
            "mudra",
            "finger",
            "validation_samples",
            "flagged_samples",
            "flagged_percentage",
            "average_deviation"
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(report_rows)

    # Overall finger-wise summary.
    print("\n========== OVERALL FINGER SUMMARY ==========")

    for finger in FINGER_LANDMARKS:

        all_entries = []

        for (mudra, current_finger), entries in results.items():

            if current_finger == finger:
                all_entries.extend(entries)

        total = len(all_entries)

        flagged = sum(
            item["flagged"] for item in all_entries
        )

        percentage = (
            flagged / total * 100 if total else 0
        )

        print(
            f"{finger.upper():<8} "
            f"Flagged: {flagged}/{total} "
            f"({percentage:.2f}%)"
        )

    print("\n========== FINAL SUMMARY ==========")
    print("Validation samples:", len(validation_samples))
    print("Mudra classes:", len(samples_by_mudra))
    print("Mudras with references:", len(reference_cache))
    print("Missing references:", missing_references)
    print("Calibration thresholds:", len(thresholds))
    print("Evaluation records:", len(report_rows))
    print("Report saved to:", OUTPUT_PATH)

    print("\n===================================")


if __name__ == "__main__":
    main()
