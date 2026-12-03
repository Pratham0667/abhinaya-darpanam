
from app.services.normalization import normalize_landmarks
from app.services.similarity_matching import find_nearest_mudra


CONFIDENCE_THRESHOLD = 0.99


def recognize_from_landmarks(landmarks):
    """
    Recognize a mudra from 21 MediaPipe hand landmarks.
    """

    if landmarks is None:
        return {
            "status": "no_hand_detected",
            "message": "No hand landmarks were provided."
        }

    # Step 1: Normalize the 21 hand landmarks.
    normalized_vector = normalize_landmarks(landmarks)

    # Step 2: Search the training reference vectors.
    matches = find_nearest_mudra(normalized_vector, limit=3)

    if not matches:
        return {
            "status": "no_matches",
            "message": "No reference mudra matches were found.",
            "matches": []
        }

    # Step 3: Get the best matching reference sample.
    best_match = matches[0]
    similarity_score = float(best_match["similarity_score"])

    # Step 4: Apply the provisional confidence threshold.
    if similarity_score < CONFIDENCE_THRESHOLD:
        return {
            "status": "uncertain",
            "message": "Gesture could not be recognized confidently. Please try again.",
            "predicted_mudra": best_match["mudra_name"],
            "similarity_score": similarity_score,
            "matches": matches
        }

    return {
        "status": "recognized",
        "message": "Mudra recognized successfully.",
        "predicted_mudra": best_match["mudra_name"],
        "mudra_id": best_match["mudra_id"],
        "similarity_score": similarity_score,
        "matches": matches
    }
