
"""
Finger-wise corrective feedback generator.

Uses calibrated, mudra-specific and finger-specific
deviation thresholds from feedback_thresholds.csv.
"""

import csv
from pathlib import Path

import numpy as np

from app.database.vector_store import get_reference_vectors


# Project root: backend/
PROJECT_ROOT = Path(__file__).resolve().parents[2]

THRESHOLD_FILE = (
    PROJECT_ROOT
    / "dataset"
    / "analysis"
    / "feedback_thresholds.csv"
)


FINGER_LANDMARKS = {
    "thumb": list(range(1, 5)),
    "index": list(range(5, 9)),
    "middle": list(range(9, 13)),
    "ring": list(range(13, 17)),
    "little": list(range(17, 21)),
}


def load_feedback_thresholds():
    """
    Load calibrated thresholds from the CSV file.

    Returns:
        Dictionary containing thresholds indexed by
        (mudra_name, finger_name).
    """

    if not THRESHOLD_FILE.exists():
        raise FileNotFoundError(
            f"Feedback threshold file not found: {THRESHOLD_FILE}"
        )

    thresholds = {}

    with open(
        THRESHOLD_FILE,
        "r",
        newline="",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "mudra",
            "finger",
            "train_95th_percentile"
        }

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError(
                "Feedback threshold CSV is missing required columns."
            )

        for row in reader:
            mudra = row["mudra"].strip()
            finger = row["finger"].strip().lower()

            threshold = float(row["train_95th_percentile"])

            if not np.isfinite(threshold) or threshold < 0:
                raise ValueError(
                    f"Invalid threshold for {mudra}, {finger}."
                )

            thresholds[(mudra, finger)] = threshold

    return thresholds


def calculate_finger_deviation(
    user_points,
    reference_points,
    indices
):
    """
    Calculate mean Euclidean landmark deviation for one finger.
    """

    user_finger = user_points[indices]
    reference_finger = reference_points[indices]

    distances = np.linalg.norm(
        user_finger - reference_finger,
        axis=1
    )

    return float(np.mean(distances))


def generate_feedback(payload):
    """
    Generate calibrated finger-wise feedback.

    Expected payload:
    {
        "mudra_name": "Mrigasirsha",
        "landmarks": [[x, y, z], ...]
    }
    """

    if not isinstance(payload, dict):
        raise ValueError("Payload must be a dictionary.")

    mudra_name = payload.get("mudra_name")
    landmarks = payload.get("landmarks")

    if not isinstance(mudra_name, str) or not mudra_name.strip():
        raise ValueError("A valid mudra name is required.")

    mudra_name = mudra_name.strip()

    if landmarks is None:
        raise ValueError("User landmarks are required.")

    user_points = np.asarray(
        landmarks,
        dtype=np.float64
    )

    if user_points.shape != (21, 3):
        raise ValueError(
            "Expected exactly 21 landmarks with 3 coordinates each."
        )

    if not np.isfinite(user_points).all():
        raise ValueError(
            "Landmarks contain invalid numerical values."
        )

    # Load calibrated thresholds.
    thresholds = load_feedback_thresholds()

    # Retrieve training reference vectors.
    reference_vectors = get_reference_vectors(mudra_name)

    if not reference_vectors:
        return {
            "status": "no_reference",
            "mudra_name": mudra_name,
            "message": f"No reference vectors found for {mudra_name}.",
            "finger_feedback": {}
        }

    # Convert reference vectors into landmark arrays.
    reference_points = np.asarray(
        reference_vectors,
        dtype=np.float64
    ).reshape(-1, 21, 3)

    # Calculate representative reference landmarks.
    representative_points = np.median(
        reference_points,
        axis=0
    )

    finger_feedback = {}

    for finger, indices in FINGER_LANDMARKS.items():

        threshold_key = (mudra_name, finger)

        if threshold_key not in thresholds:
            raise ValueError(
                f"No calibrated threshold found for "
                f"{mudra_name} - {finger}."
            )

        threshold = thresholds[threshold_key]

        deviation = calculate_finger_deviation(
            user_points,
            representative_points,
            indices
        )

        if deviation <= threshold:
            status = "close"
            message = (
                f"Your {finger} finger is within the "
                "calibrated reference tolerance."
            )
        else:
            status = "needs_adjustment"
            message = (
                f"Your {finger} finger differs from the "
                "calibrated reference range. "
                "Try adjusting its position."
            )

        finger_feedback[finger] = {
            "deviation": round(deviation, 6),
            "threshold": round(threshold, 6),
            "status": status,
            "message": message
        }

    needs_adjustment = [
        finger
        for finger, details in finger_feedback.items()
        if details["status"] == "needs_adjustment"
    ]

    if needs_adjustment:
        overall_message = (
            "Some fingers are outside their calibrated "
            "reference tolerances. Review the finger-wise feedback."
        )
    else:
        overall_message = (
            "All five fingers are within their calibrated "
            "reference tolerances."
        )

    return {
        "status": "success",
        "mudra_name": mudra_name,
        "message": overall_message,
        "finger_feedback": finger_feedback
    }
