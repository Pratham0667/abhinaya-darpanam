import cv2
import numpy as np
from flask import Blueprint, current_app, jsonify, request
from app.services.mudra_recognition import recognize_from_landmarks
from app.services.hand_detection import detect_multiple_hands
from app.utils.validators import validate_landmarks_payload
from app.middleware.auth_middleware import token_required

recognition_bp = Blueprint("recognition", __name__)


@recognition_bp.post("/hand-landmarks")
@token_required
def hand_landmarks():
    """Extract 21 MediaPipe landmarks from an uploaded image."""
    uploaded = request.files.get("image") or request.files.get("file")

    if uploaded is None:
        return jsonify({
            "status": "error",
            "message": "An image file is required.",
        }), 400

    try:
        encoded = np.frombuffer(uploaded.read(), dtype=np.uint8)
        image = cv2.imdecode(encoded, cv2.IMREAD_COLOR)

        if image is None:
            return jsonify({
                "status": "error",
                "message": "The uploaded file is not a valid image.",
            }), 400

        detected_hands = detect_multiple_hands(image)

        if not detected_hands:
            return jsonify({
                "status": "no_hand_detected",
                "message": "No hand was detected.",
                "landmarks": None,
                "hands": [],
                "detected_hand_count": 0,
            }), 200

        return jsonify({
            "status": "success",
            "message": "Hand landmarks extracted.",
            "landmarks": detected_hands[0]["landmarks"],
            "hands": detected_hands,
            "detected_hand_count": len(detected_hands),
        }), 200

    except (ValueError, TypeError) as error:
        return jsonify({
            "status": "error",
            "message": str(error),
        }), 400
    except Exception:
        current_app.logger.exception("Hand landmark extraction failed.")
        return jsonify({
            "status": "error",
            "message": "Unable to extract hand landmarks.",
        }), 500


@recognition_bp.post("/recognize")
def recognize():
    payload = request.get_json(silent=True)
    error = validate_landmarks_payload(payload, require_complete=False)
    if error:
        return jsonify({"error": error}), 400

    try:
        result = recognize_from_landmarks(payload["landmarks"])
        return jsonify(result), 200
    except (ValueError, TypeError) as error:
        return jsonify({
            "status": "error",
            "message": str(error),
        }), 400
    except Exception:
        current_app.logger.exception("Standalone recognition failed.")
        return jsonify({
            "status": "error",
            "message": "Recognition could not be completed.",
        }), 500
