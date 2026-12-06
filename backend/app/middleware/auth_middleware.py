
import logging
import os
from functools import wraps

import jwt
from flask import request, jsonify, g
from jwt import PyJWKClient


logger = logging.getLogger(__name__)


def token_required(view_function):
    @wraps(view_function)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")

        if not auth_header.startswith("Bearer "):
            return jsonify({
                "status": "error",
                "message": "Authorization token is required."
            }), 401

        token = auth_header.split(" ", 1)[1].strip()

        if not token:
            return jsonify({
                "status": "error",
                "message": "Authorization token is missing."
            }), 401

        supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")

        if not supabase_url:
            return jsonify({
                "status": "error",
                "message": "Authentication configuration is missing."
            }), 500

        try:
            jwks_url = (
                f"{supabase_url}/auth/v1/.well-known/jwks.json"
            )

            jwks_client = PyJWKClient(jwks_url)
            signing_key = jwks_client.get_signing_key_from_jwt(token)

            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=[signing_key.algorithm_name],
                audience="authenticated",
                issuer=f"{supabase_url}/auth/v1",
                options={
                    "require": ["exp", "sub", "iss", "aud"]
                }
            )

            g.current_user_id = payload["sub"]
            g.current_user = payload

        except jwt.ExpiredSignatureError:
            return jsonify({
                "status": "error",
                "message": "Access token has expired."
            }), 401

        except jwt.InvalidTokenError:
            return jsonify({
                "status": "error",
                "message": "Invalid access token."
            }), 401

        except Exception:
            logger.exception("Unable to verify an authentication token.")
            return jsonify({
                "status": "error",
                "message": "Unable to verify authentication token."
            }), 401

        return view_function(*args, **kwargs)

    return decorated
