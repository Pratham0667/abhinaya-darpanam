
import cv2
import numpy as np
from flask import Blueprint, jsonify, request, g, current_app

from app.middleware.auth_middleware import token_required

from app.services.practice_service import (
    start_practice_session,
    list_practice_sessions,
    finish_practice_session,
    cancel_practice,
    validate_session_id,
    SessionStateConflictError,
)

from app.services.recognition_result_service import (
    save_practice_recognition,
    HandCountMismatchError,
    SessionNotFoundError,
    SessionNotActiveError,
    UnsupportedHandCountError,
    save_practice_recognition_window,
)

from app.utils.validators import validate_landmarks_payload
from app.models.recognition_result_model import get_practice_recognition_results
from app.models.practice_model import get_practice_session
from app.services.prediction_stabilizer import get_stabilization_settings


practice_bp = Blueprint("practice", __name__)


def session_to_dict(session):
    return {
        "id": str(session[0]),
        "user_id": str(session[1]),
        "mode": session[2],
        "target_mudra_id": session[3],
        "started_at": session[4].isoformat(),
        "ended_at": (
            session[5].isoformat() if session[5] else None
        ),
        "status": session[6],
        "recognition_settings": get_stabilization_settings(
            current_app.config
        ),
    }


# --------------------------------------------------
# CREATE PRACTICE SESSION
# --------------------------------------------------

@practice_bp.post("/practice/sessions")
@token_required
def create_session():

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "status": "error",
            "message": "Request body must be a JSON object."
        }), 400

    mode = payload.get("mode")

    target_mudra_id = payload.get("target_mudra_id")

    try:
        session = start_practice_session(
            g.current_user_id,
            mode,
            target_mudra_id
        )

        return jsonify({
            "status": "success",
            "message": "Practice session started.",
            "session": session_to_dict(session)
        }), 201

    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400


# --------------------------------------------------
# GET USER PRACTICE SESSIONS
# --------------------------------------------------

@practice_bp.get("/practice/sessions")
@token_required
def get_sessions():

    try:
        sessions = list_practice_sessions(
            g.current_user_id
        )

        return jsonify({
            "status": "success",
            "sessions": [
                session_to_dict(session)
                for session in sessions
            ]
        }), 200

    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400


# --------------------------------------------------
# COMPLETE PRACTICE SESSION
# --------------------------------------------------

@practice_bp.patch("/practice/sessions/<session_id>/complete")
@token_required
def complete_session(session_id):

    try:
        session = finish_practice_session(
            session_id,
            g.current_user_id
        )

        if session is None:
            return jsonify({
                "status": "error",
                "message": "Practice session not found."
            }), 404

        return jsonify({
            "status": "success",
            "message": "Practice session completed.",
            "session": session_to_dict(session)
        }), 200

    except SessionStateConflictError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 409

    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400


# --------------------------------------------------
# CANCEL PRACTICE SESSION
# --------------------------------------------------

@practice_bp.patch("/practice/sessions/<session_id>/cancel")
@token_required
def cancel_session(session_id):

    try:
        session = cancel_practice(
            session_id,
            g.current_user_id
        )

        if session is None:
            return jsonify({
                "status": "error",
                "message": "Practice session not found."
            }), 404

        return jsonify({
            "status": "success",
            "message": "Practice session cancelled.",
            "session": session_to_dict(session)
        }), 200

    except SessionStateConflictError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 409

    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400


# --------------------------------------------------
# LIST RECOGNITION RESULTS FOR A PRACTICE SESSION
# --------------------------------------------------

@practice_bp.get("/practice/sessions/<session_id>/recognitions")
@token_required
def get_session_recognitions(session_id):

    try:
        session_id = validate_session_id(session_id)
        session = get_practice_session(
            session_id,
            g.current_user_id
        )

        if session is None:
            return jsonify({
                "status": "error",
                "message": "Practice session not found."
            }), 404

        rows = get_practice_recognition_results(
            session_id,
            g.current_user_id
        )

        recognitions = [
            {
                "id": str(row[0]),
                "session_id": str(row[1]),
                "predicted_mudra_id": row[2],
                "similarity_score": row[3],
                "feedback": row[4],
                "feedback_details": row[5],
                "created_at": row[6].isoformat(),
                "outcome": row[7],
                "mode": row[8],
                "target_mudra_id": row[9],
                "target_mudra_name": row[10],
                "detected_mudra_name": row[11],
            }
            for row in rows
        ]

        return jsonify({
            "status": "success",
            "session": session_to_dict(session),
            "count": len(recognitions),
            "recognitions": recognitions
        }), 200

    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except Exception:
        current_app.logger.exception(
            "Failed to retrieve practice recognition results."
        )
        return jsonify({
            "status": "error",
            "message": "Unable to retrieve recognition results."
        }), 500


# --------------------------------------------------
# SAVE RECOGNITION RESULT TO PRACTICE SESSION
# --------------------------------------------------

@practice_bp.post(
    "/practice/sessions/<session_id>/recognitions"
)
@token_required
def save_session_recognition(session_id):

    payload = request.get_json(silent=True)

    no_hand_detected = (
        isinstance(payload, dict)
        and payload.get("detected_hand_count") == 0
        and not isinstance(payload.get("detected_hand_count"), bool)
        and payload.get("landmarks") is None
    )
    error = None if no_hand_detected else validate_landmarks_payload(payload)

    if error:
        return jsonify({
            "status": "error",
            "message": error
        }), 400

    try:
        result = save_practice_recognition(
            session_id=session_id,
            user_id=g.current_user_id,
            landmarks=payload.get("landmarks"),
            detected_hand_count=payload.get("detected_hand_count", 1),
        )

        return jsonify({
            "status": "success",
            "message": "Recognition result saved successfully.",
            **result
        }), 201

    except SessionNotFoundError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 404

    except SessionNotActiveError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 409

    except HandCountMismatchError as error:
        return jsonify({
            "status": "error",
            "message": str(error),
            "detected_hand_count": error.detected_count,
            "required_hand_count": error.required_count,
        }), 422

    except UnsupportedHandCountError as error:
        return jsonify({
            "status": "error",
            "message": str(error),
        }), 422

    except (ValueError, TypeError) as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except FileNotFoundError:
        return jsonify({
            "status": "error",
            "message": "Feedback configuration file is missing."
        }), 500

    except Exception:
        current_app.logger.exception(
            "Failed to save practice recognition result."
        )

        return jsonify({
            "status": "error",
            "message": (
                "Unable to process and save recognition result."
            )
        }), 500


@practice_bp.post(
    "/practice/sessions/<session_id>/recognitions/stabilized"
)
@token_required
def save_stabilized_session_recognition(session_id):
    settings = get_stabilization_settings(current_app.config)
    uploaded_frames = request.files.getlist("frames")
    if len(uploaded_frames) != settings["window_size"]:
        return jsonify({
            "status": "error",
            "message": (
                "The uploaded frame count must match the configured "
                f"stability window ({settings['window_size']})."
            ),
        }), 400

    try:
        normalized_session_id = validate_session_id(session_id)
        session = get_practice_session(
            normalized_session_id,
            g.current_user_id,
        )
        if session is None:
            return jsonify({
                "status": "error",
                "message": "Practice session not found.",
            }), 404
        if session[6] != "active":
            return jsonify({
                "status": "error",
                "message": (
                    "Recognition results can only be saved to active sessions."
                ),
            }), 409

        images = []
        for frame_index, uploaded_frame in enumerate(uploaded_frames):
            encoded = np.frombuffer(uploaded_frame.read(), dtype=np.uint8)
            image = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
            if image is None:
                return jsonify({
                    "status": "error",
                    "message": (
                        f"Uploaded webcam frame {frame_index + 1} is not "
                        "a valid image."
                    ),
                }), 400
            images.append(image)

        result = save_practice_recognition_window(
            session_id=normalized_session_id,
            user_id=g.current_user_id,
            images=images,
            settings=settings,
        )
        return jsonify({
            "status": "success",
            "message": "Stabilized recognition result saved successfully.",
            **result,
        }), 201

    except SessionNotFoundError as error:
        return jsonify({
            "status": "error",
            "message": str(error),
        }), 404
    except SessionNotActiveError as error:
        return jsonify({
            "status": "error",
            "message": str(error),
        }), 409
    except HandCountMismatchError as error:
        return jsonify({
            "status": "error",
            "message": str(error),
            "detected_hand_count": error.detected_count,
            "required_hand_count": error.required_count,
        }), 422
    except UnsupportedHandCountError as error:
        return jsonify({
            "status": "error",
            "message": str(error),
        }), 422
    except (ValueError, TypeError) as error:
        return jsonify({
            "status": "error",
            "message": str(error),
        }), 400
    except FileNotFoundError:
        return jsonify({
            "status": "error",
            "message": "Feedback configuration file is missing.",
        }), 500
    except Exception:
        current_app.logger.exception(
            "Failed to stabilize and save practice recognition."
        )
        return jsonify({
            "status": "error",
            "message": "Unable to process and save stabilized recognition.",
        }), 500
