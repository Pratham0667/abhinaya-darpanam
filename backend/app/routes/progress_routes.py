
from flask import Blueprint, jsonify, g, current_app

from app.middleware.auth_middleware import token_required
from app.services.progress_service import get_user_progress


progress_bp = Blueprint("progress", __name__)


@progress_bp.get("/progress")
@token_required
def progress():

    try:
        result = get_user_progress(g.current_user_id)

        return jsonify({
            "status": "success",
            "message": "Progress retrieved successfully.",
            "progress": result
        }), 200

    except Exception:
        current_app.logger.exception(
            "Failed to retrieve user progress."
        )

        return jsonify({
            "status": "error",
            "message": "Unable to retrieve progress."
        }), 500
