
import math


def validate_landmarks_payload(payload, require_complete=True):
    """
    Validate incoming MediaPipe landmark payload.

    Expected format:
    {
        "landmarks": [
            [x, y, z],
            ...
        ]
    }

    Exactly 21 landmarks are required.
    """

    if not isinstance(payload, dict):
        return "Request body must be a JSON object."

    landmarks = payload.get("landmarks")

    if not isinstance(landmarks, list):
        return "'landmarks' must be a list."

    if len(landmarks) != 21:
        return "Exactly 21 landmarks are required."

    for index, point in enumerate(landmarks):

        if not isinstance(point, (list, tuple)) or len(point) != 3:

            return (
                f"Landmark {index} must contain "
                "x, y, and z coordinates."
            )

        for value in point:

            if isinstance(value, bool) or not isinstance(
                value, (int, float)
            ):

                return (
                    f"Landmark {index} coordinates "
                    "must be numeric."
                )

            if not math.isfinite(value):

                return (
                    f"Landmark {index} contains "
                    "an invalid coordinate."
                )

    return None
