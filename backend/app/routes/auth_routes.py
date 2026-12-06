
import json
import os
import io
from urllib.parse import quote
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import Blueprint, jsonify, request, g
from app.middleware.auth_middleware import token_required
from app.database.db_connection import get_connection
from PIL import Image

auth_bp = Blueprint("auth", __name__)


def supabase_auth_request(endpoint, payload):
    """Send an authentication request to Supabase."""

    supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    api_key = os.getenv("SUPABASE_ANON_KEY", "")

    if not supabase_url or not api_key:
        raise RuntimeError("Supabase authentication configuration is missing.")

    url = f"{supabase_url}/auth/v1/{endpoint}"

    req = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "apikey": api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(req, timeout=15) as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        try:
            body = json.loads(error.read().decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            body = {"message": "Supabase authentication request failed."}

        return error.code, body

    except URLError as error:
        raise ConnectionError(
            "Could not connect to Supabase Auth."
        ) from error


def get_error_message(data):
    return (
        data.get("msg")
        or data.get("message")
        or data.get("error_description")
        or data.get("error")
        or "Authentication request failed."
    )


def supabase_user_request(access_token, payload):
    supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    api_key = os.getenv("SUPABASE_ANON_KEY", "")
    if not supabase_url or not api_key:
        raise RuntimeError("Supabase authentication configuration is missing.")

    req = Request(
        f"{supabase_url}/auth/v1/user",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "apikey": api_key,
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="PUT",
    )
    try:
        with urlopen(req, timeout=15) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        try:
            body = json.loads(error.read().decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            body = {"message": "Supabase profile update failed."}
        return error.code, body
    except URLError as error:
        raise ConnectionError("Could not connect to Supabase Auth.") from error


@auth_bp.get("/auth/profile")
@token_required
def get_profile():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT full_name FROM public.profiles WHERE id = %s;",
                (g.current_user_id,),
            )
            row = cur.fetchone()
    finally:
        conn.close()

    metadata = g.current_user.get("user_metadata") or {}
    return jsonify({
        "status": "success",
        "profile": {
            "id": g.current_user_id,
            "email": g.current_user.get("email") or "",
            "email_verified": bool(g.current_user.get("email_confirmed_at")),
            "full_name": (
                row[0]
                if row and row[0]
                else metadata.get("full_name") or metadata.get("name") or ""
            ),
            "avatar_url": metadata.get("avatar_url") or "",
        },
    }), 200


@auth_bp.patch("/auth/profile")
@token_required
def update_profile():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"status": "error", "message": "Request body must be a JSON object."}), 400

    full_name = payload.get("full_name")
    if not isinstance(full_name, str):
        return jsonify({"status": "error", "message": "Full name is required."}), 400
    full_name = " ".join(full_name.strip().split())
    if not 1 <= len(full_name) <= 100:
        return jsonify({"status": "error", "message": "Full name must contain 1 to 100 characters."}), 400

    access_token = request.headers["Authorization"].split(" ", 1)[1].strip()
    try:
        status_code, data = supabase_user_request(
            access_token,
            {"data": {"full_name": full_name}},
        )
        if status_code >= 400:
            return jsonify({"status": "error", "message": get_error_message(data)}), status_code
    except (RuntimeError, ConnectionError) as error:
        return jsonify({"status": "error", "message": str(error)}), 502

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO public.profiles (id, full_name)
                VALUES (%s, %s)
                ON CONFLICT (id)
                DO UPDATE SET full_name = EXCLUDED.full_name,
                              updated_at = NOW();
                """,
                (g.current_user_id, full_name),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        return jsonify({"status": "error", "message": "Unable to save profile information."}), 500
    finally:
        conn.close()

    return jsonify({
        "status": "success",
        "message": "Profile updated successfully.",
        "profile": {
            "id": g.current_user_id,
            "email": g.current_user.get("email") or "",
            "email_verified": bool(g.current_user.get("email_confirmed_at")),
            "full_name": full_name,
            "avatar_url": (g.current_user.get("user_metadata") or {}).get("avatar_url") or "",
        },
    }), 200


@auth_bp.patch("/auth/password")
@token_required
def update_password():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"status": "error", "message": "Request body must be a JSON object."}), 400
    new_password = payload.get("new_password")
    if not isinstance(new_password, str) or len(new_password) < 8:
        return jsonify({"status": "error", "message": "Password must contain at least 8 characters."}), 400

    access_token = request.headers["Authorization"].split(" ", 1)[1].strip()
    try:
        status_code, data = supabase_user_request(
            access_token,
            {"password": new_password},
        )
    except (RuntimeError, ConnectionError) as error:
        return jsonify({"status": "error", "message": str(error)}), 502

    if status_code >= 400:
        return jsonify({"status": "error", "message": get_error_message(data)}), status_code
    return jsonify({"status": "success", "message": "Password updated successfully."}), 200


def validate_profile_image(uploaded):
    if uploaded is None:
        return None, "A profile image is required."
    if uploaded.mimetype not in ("image/jpeg", "image/png", "image/webp"):
        return None, "Only JPEG, PNG and WebP images are allowed."
    content = uploaded.read()
    if len(content) > 5 * 1024 * 1024:
        return None, "Profile image must be 5 MB or smaller."
    try:
        image = Image.open(io.BytesIO(content))
        image.verify()
    except Exception:
        return None, "The uploaded file is not a valid image."
    if image.format not in ("JPEG", "PNG", "WEBP"):
        return None, "Only JPEG, PNG and WebP images are allowed."
    return content, None


def supabase_storage_request(method, path, body=None, content_type=None):
    supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    service_role_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    if not supabase_url or not service_role_key:
        raise RuntimeError("Secure profile photo storage is not configured.")
    req = Request(
        f"{supabase_url}/storage/v1/object/{path}",
        data=body,
        headers={
            "apikey": service_role_key,
            "Authorization": f"Bearer {service_role_key}",
            **({"x-upsert": "true"} if method == "POST" else {}),
            **({"Content-Type": content_type} if content_type else {}),
        },
        method=method,
    )
    try:
        with urlopen(req, timeout=30) as response:
            raw = response.read()
            return response.status, json.loads(raw.decode("utf-8")) if raw else {}
    except HTTPError as error:
        try:
            body = json.loads(error.read().decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            body = {"message": "Profile photo storage request failed."}
        return error.code, body
    except URLError as error:
        raise ConnectionError("Could not connect to Supabase Storage.") from error


@auth_bp.post("/auth/profile/photo")
@token_required
def upload_profile_photo():
    uploaded = request.files.get("photo")
    content, error = validate_profile_image(uploaded)
    if error:
        return jsonify({"status": "error", "message": error}), 400

    bucket = os.getenv("SUPABASE_PROFILE_BUCKET", "profile-photos")
    extension = {
        "image/jpeg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
    }[uploaded.mimetype]
    object_path = f"{bucket}/{g.current_user_id}/avatar.{extension}"
    try:
        status_code, data = supabase_storage_request(
            "POST",
            object_path,
            body=content,
            content_type=uploaded.mimetype,
        )
    except (RuntimeError, ConnectionError) as error:
        return jsonify({"status": "error", "message": str(error)}), 503
    if status_code >= 400:
        return jsonify({
            "status": "error",
            "message": get_error_message(data),
        }), status_code

    supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    avatar_url = f"{supabase_url}/storage/v1/object/public/{quote(bucket)}/{g.current_user_id}/avatar.{extension}"
    access_token = request.headers["Authorization"].split(" ", 1)[1].strip()
    try:
        status_code, data = supabase_user_request(
            access_token,
            {"data": {"avatar_url": avatar_url}},
        )
    except (RuntimeError, ConnectionError) as error:
        return jsonify({"status": "error", "message": str(error)}), 503
    if status_code >= 400:
        return jsonify({"status": "error", "message": get_error_message(data)}), status_code

    return jsonify({
        "status": "success",
        "message": "Profile photo uploaded successfully.",
        "avatar_url": avatar_url,
    }), 200


@auth_bp.delete("/auth/profile/photo")
@token_required
def remove_profile_photo():
    bucket = os.getenv("SUPABASE_PROFILE_BUCKET", "profile-photos")
    supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    service_role_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    if not supabase_url or not service_role_key:
        return jsonify({"status": "error", "message": "Secure profile photo storage is not configured."}), 503

    for extension in ("jpg", "png", "webp"):
        object_path = f"{bucket}/{g.current_user_id}/avatar.{extension}"
        try:
            supabase_storage_request("DELETE", object_path)
        except (RuntimeError, ConnectionError):
            return jsonify({"status": "error", "message": "Unable to remove profile photo."}), 503

    access_token = request.headers["Authorization"].split(" ", 1)[1].strip()
    try:
        status_code, data = supabase_user_request(
            access_token,
            {"data": {"avatar_url": ""}},
        )
    except (RuntimeError, ConnectionError) as error:
        return jsonify({"status": "error", "message": str(error)}), 503
    if status_code >= 400:
        return jsonify({"status": "error", "message": get_error_message(data)}), status_code
    return jsonify({"status": "success", "message": "Profile photo removed.", "avatar_url": ""}), 200


@auth_bp.post("/auth/register")
def register():
    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "status": "error",
            "message": "Request body must be a JSON object."
        }), 400

    email = payload.get("email")
    password = payload.get("password")
    full_name = payload.get("full_name", "")

    if not isinstance(email, str) or not email.strip():
        return jsonify({
            "status": "error",
            "message": "A valid email address is required."
        }), 400

    if not isinstance(password, str) or len(password) < 8:
        return jsonify({
            "status": "error",
            "message": "Password must contain at least 8 characters."
        }), 400

    try:
        status_code, data = supabase_auth_request(
            "signup",
            {
                "email": email.strip(),
                "password": password,
                "data": {"full_name": full_name.strip()}
                if isinstance(full_name, str) else {},
            },
        )

        if status_code >= 400:
            return jsonify({
                "status": "error",
                "message": get_error_message(data),
            }), status_code

        if data.get("access_token"):
            return jsonify({
                "status": "success",
                "message": "Registration successful.",
                "access_token": data["access_token"],
                "refresh_token": data.get("refresh_token"),
                "user": data.get("user"),
            }), 201

        return jsonify({
            "status": "confirmation_required",
            "message": "Registration successful. Please confirm your email before logging in.",
            "user": data.get("user"),
        }), 201

    except RuntimeError as error:
        return jsonify({
            "status": "error",
            "message": str(error),
        }), 500

    except ConnectionError as error:
        return jsonify({
            "status": "error",
            "message": str(error),
        }), 502


@auth_bp.post("/auth/login")
def login():
    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "status": "error",
            "message": "Request body must be a JSON object."
        }), 400

    email = payload.get("email")
    password = payload.get("password")

    if not isinstance(email, str) or not email.strip():
        return jsonify({
            "status": "error",
            "message": "A valid email address is required."
        }), 400

    if not isinstance(password, str) or not password:
        return jsonify({
            "status": "error",
            "message": "Password is required."
        }), 400

    try:
        status_code, data = supabase_auth_request(
            "token?grant_type=password",
            {
                "email": email.strip(),
                "password": password,
            },
        )

        if status_code >= 400:
            return jsonify({
                "status": "error",
                "message": get_error_message(data),
            }), status_code

        if not data.get("access_token"):
            return jsonify({
                "status": "error",
                "message": "Login did not return an access token."
            }), 502

        return jsonify({
            "status": "success",
            "message": "Login successful.",
            "access_token": data["access_token"],
            "refresh_token": data.get("refresh_token"),
            "expires_in": data.get("expires_in"),
            "token_type": data.get("token_type"),
            "user": data.get("user"),
        }), 200

    except RuntimeError as error:
        return jsonify({
            "status": "error",
            "message": str(error),
        }), 500

    except ConnectionError as error:
        return jsonify({
            "status": "error",
            "message": str(error),
        }), 502
