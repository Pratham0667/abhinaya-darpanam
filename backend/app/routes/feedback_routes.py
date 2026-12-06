
from flask import Blueprint, current_app, jsonify, request

from app.services.feedback_generator import (
    FeedbackThresholdConfigurationError,
    generate_feedback,
)


feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.post("/feedback")
def feedback():

    payload = request.get_json(silent=True)

    # Validate request body
    if not isinstance(payload, dict):
        return jsonify({
            "status": "error",
            "message": "Request body must be a JSON object."
        }), 400

    try:

        result = generate_feedback(payload)

        # No matching reference vectors
        if result.get("status") == "no_reference":
            return jsonify(result), 404

        return jsonify(result), 200

    except (ValueError, TypeError) as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except (
        FeedbackThresholdConfigurationError,
        FileNotFoundError,
        OSError,
    ) as error:
        current_app.logger.error(
            "Feedback threshold configuration is unavailable: %s",
            error,
        )
        return jsonify({
            "status": "unavailable",
            "message": (
                "Finger feedback is temporarily unavailable because its "
                "threshold configuration could not be loaded."
            ),
        }), 503
