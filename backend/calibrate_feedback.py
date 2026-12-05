
import csv
import numpy as np
from collections import defaultdict


TRAIN_PATH = "dataset/splits/train.csv"
VALIDATION_PATH = "dataset/splits/validation.csv"

OUTPUT_PATH = "dataset/analysis/feedback_thresholds.csv"

# Landmark indices for each finger.
FINGER_LANDMARKS = {
    "thumb": list(range(1, 5)),
    "index": list(range(5, 9)),
    "middle": list(range(9, 13)),
    "ring": list(range(13, 17)),
    "little": list(range(17, 21)),
}

FEATURE_COLUMNS = [f"feature_{i}" for i in range(63)]


def load_dataset(path):
    """Load landmark samples from a CSV file."""

    samples = []

    with open(path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            features = np.array(
                [float(row[column]) for column in FEATURE_COLUMNS],
                dtype=np.float64
            )

            samples.append({
                "mudra": row["mudra"],
                "landmarks": features.reshape(21, 3)
            })

    return samples


def calculate_finger_deviation(user_points, reference_points, indices):
    """Calculate mean landmark distance for one finger."""

    user_finger = user_points[indices]
    reference_finger = reference_points[indices]

    distances = np.linalg.norm(
        user_finger - reference_finger,
        axis=1
    )

    return float(np.mean(distances))


def main():
    print("Loading training dataset...")
    train_samples = load_dataset(TRAIN_PATH)

    print("Loading validation dataset...")
    validation_samples = load_dataset(VALIDATION_PATH)

    # Group training samples by mudra.
    train_by_mudra = defaultdict(list)

    for sample in train_samples:
        train_by_mudra[sample["mudra"]].append(
            sample["landmarks"]
        )

    # Calculate representative landmarks for each mudra.
    reference_points = {}

    for mudra, samples in train_by_mudra.items():
        reference_points[mudra] = np.median(
            np.asarray(samples),
            axis=0
        )

    # Calculate training deviation distributions.
    train_deviations = defaultdict(list)

    for sample in train_samples:
        mudra = sample["mudra"]
        user_points = sample["landmarks"]
        reference = reference_points[mudra]

        for finger, indices in FINGER_LANDMARKS.items():
            deviation = calculate_finger_deviation(
                user_points,
                reference,
                indices
            )

            train_deviations[(mudra, finger)].append(deviation)

    # Set provisional tolerance at the 95th percentile.
    thresholds = {}

    for key, deviations in train_deviations.items():
        thresholds[key] = float(
            np.percentile(deviations, 95)
        )

    # Evaluate validation samples against training thresholds.
    validation_results = defaultdict(list)

    for sample in validation_samples:
        mudra = sample["mudra"]
        user_points = sample["landmarks"]
        reference = reference_points.get(mudra)

        if reference is None:
            continue

        for finger, indices in FINGER_LANDMARKS.items():
            deviation = calculate_finger_deviation(
                user_points,
                reference,
                indices
            )

            threshold = thresholds[(mudra, finger)]

            validation_results[(mudra, finger)].append({
                "deviation": deviation,
                "flagged": deviation > threshold
            })

    # Save calibration report.
    report_rows = []

    for mudra in sorted(train_by_mudra):
        for finger in FINGER_LANDMARKS:
            key = (mudra, finger)

            train_values = train_deviations[key]
            validation_values = validation_results[key]

            flagged_count = sum(
                item["flagged"] for item in validation_values
            )

            validation_count = len(validation_values)

            flagged_rate = (
                flagged_count / validation_count * 100
                if validation_count else 0.0
            )

            report_rows.append({
                "mudra": mudra,
                "finger": finger,
                "train_samples": len(train_values),
                "validation_samples": validation_count,
                "train_median_deviation": round(
                    float(np.median(train_values)), 6
                ),
                "train_95th_percentile": round(
                    thresholds[key], 6
                ),
                "validation_flagged": flagged_count,
                "validation_flagged_percent": round(
                    flagged_rate, 2
                )
            })

    with open(
        OUTPUT_PATH,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        fieldnames = [
            "mudra",
            "finger",
            "train_samples",
            "validation_samples",
            "train_median_deviation",
            "train_95th_percentile",
            "validation_flagged",
            "validation_flagged_percent"
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(report_rows)

    # Print overall results for each finger.
    print("\n========== FEEDBACK CALIBRATION ==========")

    for finger in FINGER_LANDMARKS:
        all_validation = []

        for (mudra, current_finger), results in validation_results.items():
            if current_finger == finger:
                all_validation.extend(results)

        total = len(all_validation)

        flagged = sum(
            item["flagged"] for item in all_validation
        )

        percentage = (
            flagged / total * 100 if total else 0
        )

        print(f"\nFinger: {finger.upper()}")
        print("Validation samples:", total)
        print("Flagged samples:", flagged)
        print("Flagged percentage:", round(percentage, 2), "%")

    print("\nTotal training samples:", len(train_samples))
    print("Total validation samples:", len(validation_samples))
    print("Mudra classes:", len(train_by_mudra))
    print("Calibration rows:", len(report_rows))
    print("\nReport saved to:", OUTPUT_PATH)
    print("\n===========================================")


if __name__ == "__main__":
    main()
