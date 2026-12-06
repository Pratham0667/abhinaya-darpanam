
import logging
import math
from time import perf_counter
from uuid import UUID

from app.models.practice_model import get_practice_session
from app.models.recognition_result_model import save_recognition_result
from app.models.mudra_model import get_mudra_by_id

from app.services.mudra_recognition import (
    recognize_from_landmarks,
    recognize_landmark_window,
)
from app.services.feedback_generator import generate_feedback
from app.services.prediction_stabilizer import stabilize_frame_predictions
from app.services.hand_detection import detect_multiple_hands


logger = logging.getLogger(__name__)


class SessionNotFoundError(Exception):
    pass


class SessionNotActiveError(Exception):
    pass


class HandCountMismatchError(ValueError):
    def __init__(self, detected_count, required_count):
        self.detected_count = detected_count
        self.required_count = required_count
        super().__init__(
            f"This mudra requires {required_count} visible hand"
            f"{'s' if required_count != 1 else ''}; "
            f"{detected_count} detected."
        )


class UnsupportedHandCountError(ValueError):
    pass


def save_practice_recognition(
    session_id,
    user_id,
    landmarks,
    detected_hand_count=1,
    recognition_override=None,
    stabilization=None,
):
    """Recognize, generate mode-specific feedback and save one attempt."""
    processing_started = perf_counter()
    phase_times = {}
    recognition_timings = {}

    try:
        session_id = str(UUID(str(session_id)))
        user_id = str(UUID(str(user_id)))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid session or user ID.")

    if (
        isinstance(detected_hand_count, bool)
        or not isinstance(detected_hand_count, int)
        or detected_hand_count not in (0, 1, 2)
    ):
        raise ValueError("Detected hand count must be zero, one or two.")
    if recognition_override is not None:
        if not isinstance(recognition_override, dict):
            raise ValueError("Precomputed recognition must be an object.")
        override_status = recognition_override.get("status")
        if override_status not in (
            "recognized",
            "uncertain",
            "no_hand_detected",
        ):
            raise ValueError("Precomputed recognition has an invalid status.")
        if override_status == "recognized" and (
            detected_hand_count != 1 or landmarks is None
        ):
            raise ValueError(
                "Accepted precomputed recognition requires one hand and landmarks."
            )
        if override_status == "no_hand_detected" and (
            detected_hand_count != 0 or landmarks is not None
        ):
            raise ValueError(
                "No-hand recognition cannot include landmarks or a hand count."
            )

    # Verify session ownership.
    phase_started = perf_counter()
    session = get_practice_session(session_id, user_id)
    phase_times["session_lookup_ms"] = round(
        (perf_counter() - phase_started) * 1000,
        2,
    )

    if session is None:
        raise SessionNotFoundError("Practice session not found.")

    if session[6] != "active":
        raise SessionNotActiveError(
            "Recognition results can only be saved to active sessions."
        )

    practice_mode = session[2]
    target_mudra_id = session[3]

    target_matched = None
    feedback_mudra_name = None
    target_mudra_name = None
    if practice_mode == "learning":
        phase_started = perf_counter()
        target_mudra = get_mudra_by_id(target_mudra_id)
        phase_times["target_lookup_ms"] = round(
            (perf_counter() - phase_started) * 1000,
            2,
        )
        if target_mudra is None:
            raise ValueError("The selected target mudra could not be found.")

        required_hand_count = target_mudra.get("hands_required", 1)
        if required_hand_count not in (1, 2):
            raise ValueError("The target mudra has an invalid hand requirement.")
        if required_hand_count > 1:
            raise UnsupportedHandCountError(
                "Two-hand mudra recognition is not supported by the current "
                "single-hand recognition model."
            )
        target_mudra_name = target_mudra["name"]
        feedback_mudra_name = target_mudra_name
        if (
            detected_hand_count not in (0, required_hand_count)
            and not (
                recognition_override
                and recognition_override.get("status") == "uncertain"
            )
        ):
            raise HandCountMismatchError(
                detected_hand_count,
                required_hand_count,
            )
    elif practice_mode == "free_practice":
        required_hand_count = 1
        if (
            detected_hand_count not in (0, required_hand_count)
            and not (
                recognition_override
                and recognition_override.get("status") == "uncertain"
            )
        ):
            raise HandCountMismatchError(
                detected_hand_count,
                required_hand_count,
            )
    else:
        raise ValueError("Invalid practice mode.")

    if detected_hand_count == 0:
        if landmarks is not None:
            raise ValueError("Landmarks must be absent when no hand is detected.")
        recognition = recognition_override or {
            "status": "no_hand_detected",
            "message": "No hand landmarks were obtained.",
            "matches": [],
        }
        phase_times["recognition_ms"] = 0.0
    elif recognition_override is not None:
        recognition = recognition_override
        phase_times["recognition_ms"] = 0.0
    else:
        if landmarks is None:
            raise ValueError("Landmarks are required when a hand is detected.")
        phase_started = perf_counter()
        recognition = recognize_from_landmarks(
            landmarks,
            timings=recognition_timings,
        )
        phase_times["recognition_ms"] = round(
            (perf_counter() - phase_started) * 1000,
            2,
        )

    if stabilization is not None:
        recognition = {
            **recognition,
            "stabilization": stabilization,
        }

    predicted_mudra_id = recognition.get("mudra_id")
    predicted_mudra_name = recognition.get("predicted_mudra")
    similarity_score = recognition.get("similarity_score")

    if similarity_score is not None:
        try:
            similarity_score = float(similarity_score)
        except (TypeError, ValueError):
            raise ValueError("Similarity score must be numeric.")

        if not math.isfinite(similarity_score):
            raise ValueError("Similarity score contains an invalid value.")

        if similarity_score < 0.0 or similarity_score > 1.0:
            raise ValueError("Similarity score must be between 0 and 1.")

    # Compare the prediction with the selected target in Learning Mode.
    is_confident_prediction = (
        recognition.get("status") == "recognized"
        and predicted_mudra_id is not None
        and similarity_score is not None
    )
    if practice_mode == "learning":
        recognition_status = recognition.get("status")
        if is_confident_prediction:
            target_matched = (
                int(predicted_mudra_id) == int(target_mudra_id)
            )

    else:
        if predicted_mudra_id is not None:
            feedback_mudra_name = predicted_mudra_name

    recognition_status = recognition.get("status")
    if recognition_status == "no_hand_detected":
        outcome = "no_hand_detected"
    elif not is_confident_prediction:
        outcome = "uncertain"
    elif practice_mode == "free_practice":
        outcome = "recognized"
    elif target_matched is True:
        outcome = "correct"
    elif target_matched is False:
        outcome = "incorrect"
    else:
        outcome = "uncertain"

    # Generate feedback against the correct mudra for the practice mode.
    feedback_result = None
    phase_started = perf_counter()

    if (
        feedback_mudra_name
        and landmarks is not None
        and is_confident_prediction
    ):
        try:
            feedback_result = generate_feedback({
                "mudra_name": feedback_mudra_name,
                "landmarks": landmarks
            })
            if not isinstance(feedback_result, dict):
                raise TypeError(
                    "Feedback generator returned an invalid response."
                )
        except Exception:
            logger.exception(
                "Finger feedback is unavailable for %s; continuing with "
                "the independent recognition result.",
                feedback_mudra_name,
            )
            feedback_result = {
                "status": "unavailable",
                "reliability": "unavailable",
                "mudra_name": feedback_mudra_name,
                "message": (
                    "Finger feedback is temporarily unavailable. "
                    "The recognition result is unaffected."
                ),
                "finger_feedback": {},
            }
    phase_times["feedback_ms"] = round(
        (perf_counter() - phase_started) * 1000,
        2,
    )

    feedback_message = (
        feedback_result.get("message")
        if feedback_result
        else recognition.get("message", "No feedback available.")
    )

    # Store recognition, comparison and finger feedback in JSONB.
    feedback_details = {
        "outcome": outcome,
        "practice_mode": practice_mode,
        "target_mudra_id": target_mudra_id,
        "target_mudra_name": target_mudra_name,
        "detected_mudra_name": (
            predicted_mudra_name
            if outcome in ("correct", "incorrect", "recognized")
            else None
        ),
        "candidate_mudra_name": predicted_mudra_name,
        "detected_hand_count": detected_hand_count,
        "required_hand_count": required_hand_count,
        "target_matched": target_matched,
        "recognition_status": recognition.get("status"),
        "recognition_message": recognition.get("message"),
        "matches": recognition.get("matches", []),
        "stabilization": stabilization,
        "feedback_status": (
            feedback_result.get("status")
            if feedback_result else None
        ),
        "feedback_reliability": (
            feedback_result.get("reliability", "unavailable")
            if feedback_result else "unavailable"
        ),
        "feedback_mudra_name": feedback_mudra_name,
        "finger_feedback": (
            feedback_result.get("finger_feedback", {})
            if feedback_result else {}
        )
    }

    # Save only if the session still belongs to the user and is active.
    phase_started = perf_counter()
    saved_result = save_recognition_result(
        session_id=session_id,
        user_id=user_id,
        predicted_mudra_id=predicted_mudra_id,
        similarity_score=similarity_score,
        outcome=outcome,
        feedback=feedback_message,
        feedback_details=feedback_details
    )
    phase_times["persist_ms"] = round(
        (perf_counter() - phase_started) * 1000,
        2,
    )

    if saved_result is None:
        raise SessionNotActiveError(
            "The session is no longer active. Result was not saved."
        )

    processing_time_ms = round(
        (perf_counter() - processing_started) * 1000,
        2,
    )

    return {
        "outcome": outcome,
        "recognition": recognition,
        "stabilization": stabilization,
        "feedback": feedback_result,
        "performance": {
            "processing_time_ms": processing_time_ms,
            "phases_ms": phase_times,
            "vector_search_ms": recognition_timings,
        },
        "practice": {
            "mode": practice_mode,
            "target_mudra_id": target_mudra_id,
            "target_mudra_name": target_mudra_name,
            "detected_mudra_name": (
                predicted_mudra_name
                if outcome in ("correct", "incorrect", "recognized")
                else None
            ),
            "candidate_mudra_name": predicted_mudra_name,
            "detected_hand_count": detected_hand_count,
            "required_hand_count": required_hand_count,
            "target_matched": target_matched,
            "outcome": outcome,
            "feedback_reliability": (
                feedback_result.get("reliability", "unavailable")
                if feedback_result else "unavailable"
            )
        },
        "saved_result": {
            "id": str(saved_result[0]),
            "session_id": str(saved_result[1]),
            "predicted_mudra_id": saved_result[2],
            "similarity_score": saved_result[3],
            "feedback": saved_result[4],
            "feedback_details": saved_result[5],
            "created_at": saved_result[6].isoformat(),
            "outcome": saved_result[7],
        }
    }


def save_practice_recognition_window(
    session_id,
    user_id,
    images,
    settings,
):
    """Extract, classify and persist one stabilized multi-frame attempt."""
    if not isinstance(images, (list, tuple)) or len(images) != settings["window_size"]:
        raise ValueError(
            "Uploaded frame count must match the configured stability window."
        )

    started = perf_counter()
    extraction_started = perf_counter()
    frame_landmarks = []
    predictions = [None] * len(images)
    detected_hand_counts = []
    for frame_index, image in enumerate(images):
        hands = detect_multiple_hands(image)
        detected_hand_counts.append(len(hands))
        if not hands:
            predictions[frame_index] = {
                "status": "no_hand_detected",
                "message": "No hand was detected in this frame.",
                "matches": [],
            }
        elif len(hands) != 1:
            predictions[frame_index] = {
                "status": "invalid_hand_count",
                "message": "The current recognizer supports one hand.",
                "detected_hand_count": len(hands),
                "matches": [],
            }
        else:
            frame_landmarks.append((frame_index, hands[0]["landmarks"]))
    extraction_ms = round((perf_counter() - extraction_started) * 1000, 2)

    vector_timings = {}
    recognition_started = perf_counter()
    if frame_landmarks:
        frame_results = recognize_landmark_window(
            [landmarks for _, landmarks in frame_landmarks],
            timings=vector_timings,
        )
        for (frame_index, _), result in zip(frame_landmarks, frame_results):
            predictions[frame_index] = result
    recognition_ms = round((perf_counter() - recognition_started) * 1000, 2)

    stabilization_started = perf_counter()
    stabilized = stabilize_frame_predictions(
        predictions,
        window_size=settings["window_size"],
        minimum_valid_frames=settings["minimum_valid_frames"],
        minimum_agreement=settings["minimum_agreement"],
    )
    stabilization_ms = round(
        (perf_counter() - stabilization_started) * 1000,
        2,
    )

    if stabilized["status"] == "recognized":
        representative_index = stabilized["stabilization"][
            "representative_frame_index"
        ]
        representative_landmarks = dict(frame_landmarks)[representative_index]
        detected_hand_count = 1
    else:
        representative_landmarks = None
        detected_hand_count = max(detected_hand_counts, default=0)

    result = save_practice_recognition(
        session_id=session_id,
        user_id=user_id,
        landmarks=representative_landmarks,
        detected_hand_count=detected_hand_count,
        recognition_override=stabilized["recognition"],
        stabilization=stabilized["stabilization"],
    )
    result["performance"]["phases_ms"].update({
        "window_landmark_extraction_ms": extraction_ms,
        "window_recognition_ms": recognition_ms,
        "stabilization_ms": stabilization_ms,
    })
    result["performance"]["vector_search_ms"] = vector_timings
    result["performance"]["processing_time_ms"] = round(
        (perf_counter() - started) * 1000,
        2,
    )
    return result
