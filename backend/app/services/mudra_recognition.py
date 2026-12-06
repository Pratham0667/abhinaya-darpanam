
import math
import numpy as np

from app.services.normalization import normalize_landmarks
from app.services.similarity_matching import (
    find_nearest_mudra,
    find_nearest_mudras_batch,
)


# Frozen acceptance threshold evaluated on the held-out validation split.
CONFIDENCE_THRESHOLD = 0.95


def _mirror_normalized_vector(vector):
    """Reflect normalized landmarks horizontally."""
    points = np.asarray(vector, dtype=np.float64).reshape(21, 3).copy()
    points[:, 0] *= -1
    return points.flatten()


def _merge_orientation_matches(original_matches, mirrored_matches, limit=3):
    """Keep the strongest match for each mudra across both orientations."""
    best_by_mudra = {}

    for match in list(original_matches) + list(mirrored_matches):
        mudra_id = match["mudra_id"]
        score = float(match["similarity_score"])

        current = best_by_mudra.get(mudra_id)

        if current is None or score > float(current["similarity_score"]):
            best_by_mudra[mudra_id] = match

    return sorted(
        best_by_mudra.values(),
        key=lambda match: float(match["similarity_score"]),
        reverse=True,
    )[:limit]


def _result_from_matches(matches):
    """Convert ranked matches into a recognition result."""
    if not matches:
        return {
            "status": "no_matches",
            "message": "No reference mudra matches were found.",
            "matches": [],
        }

    best_match = matches[0]
    similarity_score = float(best_match["similarity_score"])

    if not math.isfinite(similarity_score):
        raise ValueError("Similarity score contains an invalid value.")

    if not 0.0 <= similarity_score <= 1.0:
        raise ValueError("Similarity score must be between 0 and 1.")

    result = {
        "predicted_mudra": best_match["mudra_name"],
        "mudra_id": best_match["mudra_id"],
        "similarity_score": similarity_score,
        "matches": matches,
    }

    if similarity_score < CONFIDENCE_THRESHOLD:
        return {
            **result,
            "status": "uncertain",
            "message": (
                "Gesture could not be recognized confidently. "
                "Please try again."
            ),
        }

    return {
        **result,
        "status": "recognized",
        "message": "Mudra recognized successfully.",
    }


def recognize_from_landmarks(landmarks, timings=None):
    """
    Recognize a mudra using original and mirrored orientations.

    Accepts 21 MediaPipe landmarks.
    """
    if landmarks is None:
        return {
            "status": "no_hand_detected",
            "message": "No hand landmarks were provided.",
            "matches": [],
        }

    normalized = normalize_landmarks(landmarks)
    mirrored = _mirror_normalized_vector(normalized)

    original_matches = find_nearest_mudra(
        normalized,
        limit=3,
        timings=timings,
    )

    mirrored_matches = find_nearest_mudra(
        mirrored,
        limit=3,
        timings=timings,
    )

    matches = _merge_orientation_matches(
        original_matches,
        mirrored_matches,
    )

    return _result_from_matches(matches)


def recognize_landmark_window(landmark_frames, timings=None):
    """
    Classify multiple frames using original and mirrored orientations.

    Runs two separate batch searches to respect the backend's
    maximum batch size of nine vectors.
    """
    if not isinstance(landmark_frames, (list, tuple)) or not landmark_frames:
        raise ValueError("At least one landmark frame is required.")

    normalized_vectors = [
        normalize_landmarks(landmarks)
        for landmarks in landmark_frames
    ]

    mirrored_vectors = [
        _mirror_normalized_vector(vector)
        for vector in normalized_vectors
    ]

    # Search original orientation.
    original_results = find_nearest_mudras_batch(
        normalized_vectors,
        limit=3,
        timings=timings,
    )

    # Search mirrored orientation separately.
    mirrored_results = find_nearest_mudras_batch(
        mirrored_vectors,
        limit=3,
        timings=timings,
    )

    results = []

    for original, mirrored in zip(original_results, mirrored_results):
        matches = _merge_orientation_matches(
            original,
            mirrored,
        )

        results.append(_result_from_matches(matches))

    return results
