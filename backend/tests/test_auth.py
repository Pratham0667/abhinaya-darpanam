from unittest.mock import patch
from uuid import uuid4

from app import create_app


def test_login_requires_valid_json():
    app = create_app()
    app.config.update(TESTING=True)

    with app.test_client() as client:
        response = client.post("/api/auth/login", json={})

    assert response.status_code == 400


@patch("app.routes.auth_routes.supabase_auth_request")
def test_login_maps_supabase_errors(mock_request):
    mock_request.return_value = (401, {"message": "Invalid login credentials"})

    app = create_app()
    app.config.update(TESTING=True)

    with app.test_client() as client:
        response = client.post(
            "/api/auth/login",
            json={"email": "user@example.com", "password": "password123"},
        )

    assert response.status_code == 401
    assert response.get_json()["status"] == "error"


def authenticate_profile_request(app, method, path, mock_kwargs=None):
    mock_kwargs = mock_kwargs or {}
    user_id = str(uuid4())
    with patch(
        "app.middleware.auth_middleware.PyJWKClient"
    ) as mock_jwks, patch(
        "app.middleware.auth_middleware.jwt.decode",
        return_value={
            "sub": user_id,
            "aud": "authenticated",
            "email": "user@example.com",
            "email_confirmed_at": "2026-01-01T00:00:00Z",
            "user_metadata": {"full_name": "Test User"},
        },
    ):
        signing_key = mock_jwks.return_value.get_signing_key_from_jwt.return_value
        signing_key.key = "test-key"
        signing_key.algorithm_name = "ES256"
        with app.test_client() as client:
            return getattr(client, method)(
                path,
                headers={"Authorization": "Bearer test-token"},
                **mock_kwargs,
            )


def test_password_update_rejects_short_password():
    app = create_app()
    app.config.update(TESTING=True)
    response = authenticate_profile_request(
        app,
        "patch",
        "/api/auth/password",
        {"json": {"new_password": "short"}},
    )
    assert response.status_code == 400
