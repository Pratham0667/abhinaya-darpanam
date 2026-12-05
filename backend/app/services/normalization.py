
import numpy as np


def normalize_landmarks(landmarks):
    """
    Normalize 21 hand landmarks using wrist-centering
    and scale normalization.

    Args:
        landmarks: 21 landmarks, each containing x, y, z.

    Returns:
        A flattened NumPy array containing 63 normalized values.
    """

    if landmarks is None:
        raise ValueError("Landmarks cannot be None.")

    points = np.asarray(landmarks, dtype=np.float64)

    # Validate landmark dimensions
    if points.shape != (21, 3):
        raise ValueError(
            "Expected exactly 21 landmarks with 3 coordinates each."
        )

    # Check for invalid numerical values
    if not np.isfinite(points).all():
        raise ValueError("Landmarks contain invalid numerical values.")

    # Step 1: Move wrist (landmark 0) to the origin
    wrist = points[0]
    centered_points = points - wrist

    # Step 2: Calculate distance of each point from wrist
    distances = np.linalg.norm(centered_points, axis=1)

    # Step 3: Find maximum distance for scale normalization
    scale = np.max(distances)

    if scale == 0:
        raise ValueError("Cannot normalize landmarks with zero scale.")

    # Step 4: Normalize coordinates
    normalized_points = centered_points / scale

    # Step 5: Convert 21 x 3 into 63 values
    normalized_vector = normalized_points.flatten()

    return normalized_vector
