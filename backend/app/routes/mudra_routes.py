
from flask import Blueprint, jsonify, current_app

from app.models.mudra_model import (
    get_all_mudras,
    get_mudra_by_id
)

mudra_bp = Blueprint("mudras", __name__)


@mudra_bp.get("/mudras")
def list_mudras():
    """Return the complete mudra catalogue."""

    try:
        mudras = get_all_mudras()

        return jsonify({
            "status": "success",
            "count": len(mudras),
            "mudras": mudras
        }), 200

    except Exception:
        current_app.logger.exception("Failed to retrieve mudras")

        return jsonify({
            "status": "error",
            "message": "Unable to retrieve mudras."
        }), 500


@mudra_bp.get("/mudras/<int:mudra_id>")
def get_mudra(mudra_id):
    """Return one mudra by its ID."""

    try:
        mudra = get_mudra_by_id(mudra_id)

        if mudra is None:
            return jsonify({
                "status": "error",
                "message": "Mudra not found."
            }), 404

        return jsonify({
            "status": "success",
            "mudra": mudra
        }), 200

    except Exception:
        current_app.logger.exception("Failed to retrieve mudra")

        return jsonify({
            "status": "error",
            "message": "Unable to retrieve mudra."
        }), 500
