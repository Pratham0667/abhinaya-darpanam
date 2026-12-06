
"""
Optimized finger-wise corrective feedback generator.

- Caches calibrated thresholds from CSV.
- Caches representative reference poses per mudra.
- Avoids repeated Supabase queries during practice.
- Preserves the existing normalization and deviation calculations.
"""

import csv
from functools import lru_cache
from pathlib import Path

import numpy as np

from app.database.vector_store import get_reference_vectors
from app.models.mudra_model import MUDRA_HAND_REQUIREMENTS
from app.services.normalization import normalize_landmarks


PROJECT_ROOT = Path(__file__).resolve().parents[2]

THRESHOLD_FILE = (
    PROJECT_ROOT
    / "dataset"
    / "analysis"
    / "feedback_thresholds.csv"
)


class FeedbackThresholdConfigurationError(RuntimeError):
    """Raised when the calibrated feedback threshold file is invalid."""


FINGER_LANDMARKS = {
    "thumb": list(range(1, 5)),
    "index": list(range(5, 9)),
    "middle": list(range(9, 13)),
    "ring": list(range(13, 17)),
    "little": list(range(17, 21)),
}


@lru_cache(maxsize=1)
def _load_feedback_thresholds():
    """Read and cache all calibrated thresholds."""

    if not THRESHOLD_FILE.exists():
        raise FileNotFoundError(
            f"Feedback threshold file not found: {THRESHOLD_FILE}"
        )

    thresholds = {}

    try:
        with THRESHOLD_FILE.open(
            "r",
            newline="",
            encoding="utf-8-sig",
        ) as file:
            reader = csv.DictReader(file)
            required_columns = {
                "mudra",
                "finger",
                "train_95th_percentile",
            }
            fieldnames = [
                name.strip()
                for name in (reader.fieldnames or [])
            ]
            reader.fieldnames = fieldnames

            if len(fieldnames) != len(set(fieldnames)):
                raise FeedbackThresholdConfigurationError(
                    f"Feedback threshold CSV '{THRESHOLD_FILE}' contains "
                    "duplicate column names."
                )

            missing_columns = required_columns.difference(fieldnames)

            if missing_columns:
                available_columns = ", ".join(fieldnames) or "(none)"
                missing = ", ".join(sorted(missing_columns))
                raise FeedbackThresholdConfigurationError(
                    f"Feedback threshold CSV '{THRESHOLD_FILE}' is missing "
                    f"required columns: {missing}. "
                    f"Found columns: {available_columns}."
                )

            for row in reader:
                if None in row:
                    raise FeedbackThresholdConfigurationError(
                        f"Feedback threshold CSV '{THRESHOLD_FILE}' has an "
                        f"unexpected extra field on line {reader.line_num}."
                    )

                if all(value is None or not str(value).strip()
                       for value in row.values()):
                    continue

                mudra = (row.get("mudra") or "").strip()
                finger = (row.get("finger") or "").strip().lower()
                threshold_text = (
                    row.get("train_95th_percentile") or ""
                ).strip()

                if not mudra or not finger or not threshold_text:
                    raise FeedbackThresholdConfigurationError(
                        f"Feedback threshold CSV '{THRESHOLD_FILE}' has an "
                        f"empty required value on line {reader.line_num}."
                    )

                if finger not in FINGER_LANDMARKS:
                    raise FeedbackThresholdConfigurationError(
                        f"Unknown finger '{finger}' on line "
                        f"{reader.line_num} in '{THRESHOLD_FILE}'."
                    )

                try:
                    threshold = float(threshold_text)
                except ValueError as error:
                    raise FeedbackThresholdConfigurationError(
                        f"Invalid threshold for {mudra}, {finger} on line "
                        f"{reader.line_num} in '{THRESHOLD_FILE}'."
                    ) from error

                if not np.isfinite(threshold) or threshold < 0:
                    raise FeedbackThresholdConfigurationError(
                        f"Invalid threshold for {mudra}, {finger} on line "
                        f"{reader.line_num} in '{THRESHOLD_FILE}'."
                    )

                key = (mudra, finger)

                if key in thresholds:
                    raise FeedbackThresholdConfigurationError(
                        f"Duplicate threshold found for {mudra}, {finger} "
                        f"in '{THRESHOLD_FILE}'."
                    )

                thresholds[key] = threshold
    except (csv.Error, UnicodeError) as error:
        raise FeedbackThresholdConfigurationError(
            f"Unable to parse feedback threshold CSV '{THRESHOLD_FILE}': "
            f"{error}"
        ) from error

    expected_mudras = {
        slug.title()
        for slug in MUDRA_HAND_REQUIREMENTS
    }
    expected_keys = {
        (mudra, finger)
        for mudra in expected_mudras
        for finger in FINGER_LANDMARKS
    }
    missing_keys = expected_keys.difference(thresholds)
    unexpected_mudras = {
        mudra for mudra, _ in thresholds
    }.difference(expected_mudras)

    if missing_keys or unexpected_mudras:
        details = []
        if missing_keys:
            details.append(
                "missing mudra/finger thresholds: "
                + ", ".join(
                    f"{mudra}/{finger}"
                    for mudra, finger in sorted(missing_keys)
                )
            )
        if unexpected_mudras:
            details.append(
                "unsupported mudras: "
                + ", ".join(sorted(unexpected_mudras))
            )
        raise FeedbackThresholdConfigurationError(
            f"Feedback threshold CSV '{THRESHOLD_FILE}' is incomplete or "
            f"does not match the supported catalogue ({'; '.join(details)})."
        )

    return thresholds


def load_feedback_thresholds():
    """
    Return a copy of cached thresholds.

    Returning a copy prevents callers from accidentally
    modifying the cached dictionary.
    """
    return dict(_load_feedback_thresholds())


@lru_cache(maxsize=28)
def _get_representative_reference(mudra_name):
    """
    Retrieve reference vectors once per mudra and cache
    their median representative pose.
    """

    reference_vectors = get_reference_vectors(mudra_name)

    if reference_vectors is None:
        return None

    reference_array = np.asarray(
        reference_vectors,
        dtype=np.float64
    )

    if reference_array.size == 0:
        return None

    try:
        reference_points = reference_array.reshape(-1, 21, 3)
    except ValueError as error:
        raise ValueError(
            f"Reference vectors for {mudra_name} "
            "do not contain valid 63-dimensional samples."
        ) from error

    if not np.isfinite(reference_points).all():
        raise ValueError(
            f"Reference vectors for {mudra_name} "
            "contain invalid numerical values."
        )

    representative_points = np.median(
        reference_points,
        axis=0
    )

    # Prevent accidental modification of cached data.
    representative_points.setflags(write=False)

    return representative_points


def calculate_finger_deviation(
    user_points,
    reference_points,
    indices
):
    """Calculate mean Euclidean landmark deviation for one finger."""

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
        "mudra_name": "Katakamukha",
        "landmarks": [[x, y, z], ...]
    }

    Incoming landmarks must be raw MediaPipe coordinates.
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

    # Normalize using the same method as dataset processing.
    normalized_vector = normalize_landmarks(landmarks)

    user_points = normalized_vector.reshape(21, 3)

    # Retrieve cached thresholds.
    thresholds = _load_feedback_thresholds()

    # Retrieve cached representative reference pose.
    representative_points = _get_representative_reference(
        mudra_name
    )

    if representative_points is None:
        return {
            "status": "no_reference",
            "reliability": "unavailable",
            "mudra_name": mudra_name,
            "message": f"No reference vectors found for {mudra_name}.",
            "finger_feedback": {}
        }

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
        "reliability": "limited",
        "reliability_message": (
            "Statistical distance from training references only; "
            "this does not determine a reliable direction for correction."
        ),
        "mudra_name": mudra_name,
        "message": overall_message,
        "finger_feedback": finger_feedback
    }


def clear_feedback_cache():
    """
    Clear cached data after updating reference vectors
    or the threshold CSV.
    """

    _load_feedback_thresholds.cache_clear()
    _get_representative_reference.cache_clear()
