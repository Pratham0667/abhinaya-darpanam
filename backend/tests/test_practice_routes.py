from datetime import datetime
from unittest.mock import patch
from uuid import uuid4

from app import create_app
from app.services.recognition_result_service import SessionNotActiveError
from app.services.practice_service import SessionStateConflictError


USER_ID = str(uuid4())
SESSION_ID = str(uuid4())


def authenticate_test_request(app, method, path, mock_kwargs=None):
    mock_kwargs = mock_kwargs or {}
    with patch(
        "app.middleware.auth_middleware.PyJWKClient"
    ) as mock_jwks, patch(
        "app.middleware.auth_middleware.jwt.decode",
        return_value={"sub": USER_ID, "aud": "authenticated"},
    ):
        mock_signing_key = mock_jwks.return_value.get_signing_key_from_jwt.return_value
        mock_signing_key.key = "test-key"
        mock_signing_key.algorithm_name = "ES256"

        with app.test_client() as client:
            return getattr(client, method)(
                path,
                headers={"Authorization": "Bearer test-token"},
                **mock_kwargs,
            )


def test_cancel_session_route():
    app = create_app()
    app.config.update(TESTING=True)
    session = (
        SESSION_ID,
        USER_ID,
        "free_practice",
        None,
        datetime.now(),
        datetime.now(),
        "cancelled",
    )

    with patch(
        "app.routes.practice_routes.cancel_practice",
        return_value=session,
    ):
        response = authenticate_test_request(
            app,
            "patch",
            f"/api/practice/sessions/{SESSION_ID}/cancel",
        )

    assert response.status_code == 200
    assert response.get_json()["session"]["status"] == "cancelled"


def test_cancel_session_conflict_returns_409():
    app = create_app()
    app.config.update(TESTING=True)

    with patch(
        "app.routes.practice_routes.cancel_practice",
        side_effect=SessionStateConflictError(
            "Only active practice sessions can be cancelled."
        ),
    ):
        response = authenticate_test_request(
            app,
            "patch",
            f"/api/practice/sessions/{SESSION_ID}/cancel",
        )

    assert response.status_code == 409
    assert response.get_json()["message"] == (
        "Only active practice sessions can be cancelled."
    )


def test_cancel_session_invalid_id_returns_400():
    app = create_app()
    app.config.update(TESTING=True)

    response = authenticate_test_request(
        app,
        "patch",
        "/api/practice/sessions/not-a-uuid/cancel",
    )

    assert response.status_code == 400
    assert response.get_json()["message"] == "Invalid practice session ID."


def test_cancel_session_not_found_returns_404():
    app = create_app()
    app.config.update(TESTING=True)

    with patch(
        "app.routes.practice_routes.cancel_practice",
        return_value=None,
    ):
        response = authenticate_test_request(
            app,
            "patch",
            f"/api/practice/sessions/{SESSION_ID}/cancel",
        )

    assert response.status_code == 404
    assert response.get_json()["message"] == "Practice session not found."


def test_recognition_history_route():
    app = create_app()
    app.config.update(TESTING=True)
    created_at = datetime.now()
    session = (
        SESSION_ID,
        USER_ID,
        "learning",
        5,
        datetime.now(),
        None,
        "active",
    )
    saved_attempt = (
        "result-id",
        SESSION_ID,
        7,
        0.9987,
        "Try again.",
        {"outcome": "incorrect"},
        created_at,
        "incorrect",
        "learning",
        5,
        "Pathaka",
        "Tripataka",
    )

    with patch(
        "app.routes.practice_routes.get_practice_session",
        return_value=session,
    ), patch(
        "app.routes.practice_routes.get_practice_recognition_results",
        return_value=[saved_attempt],
    ):
        response = authenticate_test_request(
            app,
            "get",
            f"/api/practice/sessions/{SESSION_ID}/recognitions",
        )

    assert response.status_code == 200
    assert response.get_json()["count"] == 1
    assert response.get_json()["recognitions"][0]["outcome"] == "incorrect"
    assert response.get_json()["recognitions"][0]["target_mudra_name"] == "Pathaka"
    assert response.get_json()["recognitions"][0]["detected_mudra_name"] == "Tripataka"


def test_hand_landmark_route_extracts_authenticated_upload():
    from io import BytesIO

    app = create_app()
    app.config.update(TESTING=True)
    expected_landmarks = [[0.1, 0.2, 0.3]] * 21

    with patch(
        "app.routes.recognition_routes.cv2.imdecode",
        return_value=object(),
    ), patch(
        "app.routes.recognition_routes.detect_multiple_hands",
        return_value=[{
            "handedness": "left",
            "landmarks": expected_landmarks,
        }],
    ):
        response = authenticate_test_request(
            app,
            "post",
            "/api/hand-landmarks",
            {
                "data": {
                    "image": (BytesIO(b"jpeg"), "frame.jpg"),
                },
                "content_type": "multipart/form-data",
            },
        )

    assert response.status_code == 200
    assert response.get_json()["landmarks"] == expected_landmarks


def test_hand_landmark_route_reports_no_hand():
    from io import BytesIO

    app = create_app()
    app.config.update(TESTING=True)

    with patch(
        "app.routes.recognition_routes.cv2.imdecode",
        return_value=object(),
    ), patch(
        "app.routes.recognition_routes.detect_multiple_hands",
        return_value=[],
    ):
        response = authenticate_test_request(
            app,
            "post",
            "/api/hand-landmarks",
            {
                "data": {
                    "image": (BytesIO(b"jpeg"), "frame.jpg"),
                },
                "content_type": "multipart/form-data",
            },
        )

    assert response.status_code == 200
    assert response.get_json()["status"] == "no_hand_detected"


def test_hand_landmark_route_returns_both_detected_hands():
    from io import BytesIO

    app = create_app()
    app.config.update(TESTING=True)
    left = {"handedness": "left", "landmarks": [[0.1, 0.2, 0.3]] * 21}
    right = {"handedness": "right", "landmarks": [[0.4, 0.5, 0.6]] * 21}

    with patch(
        "app.routes.recognition_routes.cv2.imdecode",
        return_value=object(),
    ), patch(
        "app.routes.recognition_routes.detect_multiple_hands",
        return_value=[left, right],
    ):
        response = authenticate_test_request(
            app,
            "post",
            "/api/hand-landmarks",
            {
                "data": {"image": (BytesIO(b"jpeg"), "frame.jpg")},
                "content_type": "multipart/form-data",
            },
        )

    assert response.status_code == 200
    assert response.get_json()["detected_hand_count"] == 2
    assert response.get_json()["hands"] == [left, right]


def test_recognition_session_conflict_returns_409():
    app = create_app()
    app.config.update(TESTING=True)
    landmarks = [[0.1, 0.2, 0.3]] * 21

    with patch(
        "app.routes.practice_routes.save_practice_recognition",
        side_effect=SessionNotActiveError("The session is no longer active."),
    ):
        response = authenticate_test_request(
            app,
            "post",
            f"/api/practice/sessions/{SESSION_ID}/recognitions",
            {"json": {"landmarks": landmarks}},
        )

    assert response.status_code == 409
    assert response.get_json()["message"] == "The session is no longer active."


def test_no_hand_recognition_attempt_is_saved_with_explicit_outcome():
    app = create_app()
    app.config.update(TESTING=True)
    expected_result = {
        "outcome": "no_hand_detected",
        "recognition": {
            "status": "no_hand_detected",
            "message": "No hand landmarks were obtained.",
            "matches": [],
        },
        "saved_result": {"id": "recognition-id"},
    }

    with patch(
        "app.routes.practice_routes.save_practice_recognition",
        return_value=expected_result,
    ) as save_result:
        response = authenticate_test_request(
            app,
            "post",
            f"/api/practice/sessions/{SESSION_ID}/recognitions",
            {
                "json": {
                    "landmarks": None,
                    "detected_hand_count": 0,
                }
            },
        )

    assert response.status_code == 201
    assert response.get_json()["outcome"] == "no_hand_detected"
    save_result.assert_called_once_with(
        session_id=SESSION_ID,
        user_id=USER_ID,
        landmarks=None,
        detected_hand_count=0,
    )


def test_stabilized_recognition_route_saves_one_complete_frame_window():
    from io import BytesIO

    app = create_app()
    app.config.update(
        TESTING=True,
        RECOGNITION_STABILITY_WINDOW_SIZE=5,
    )
    active_session = (
        SESSION_ID,
        USER_ID,
        "learning",
        5,
        datetime.now(),
        None,
        "active",
    )
    frames = [
        (BytesIO(b"jpeg-frame"), f"frame-{index}.jpg")
        for index in range(5)
    ]
    result = {
        "outcome": "correct",
        "stabilization": {
            "window_size": 5,
            "valid_prediction_count": 5,
            "agreement_count": 4,
            "agreement_ratio": 0.8,
            "accepted": True,
            "frame_predictions": [],
        },
        "saved_result": {"id": "saved-once"},
    }

    with patch(
        "app.routes.practice_routes.get_practice_session",
        return_value=active_session,
    ), patch(
        "app.routes.practice_routes.cv2.imdecode",
        return_value=object(),
    ), patch(
        "app.routes.practice_routes.save_practice_recognition_window",
        return_value=result,
    ) as save_window:
        response = authenticate_test_request(
            app,
            "post",
            f"/api/practice/sessions/{SESSION_ID}/recognitions/stabilized",
            {
                "data": {"frames": frames},
                "content_type": "multipart/form-data",
            },
        )

    assert response.status_code == 201
    assert response.get_json()["saved_result"]["id"] == "saved-once"
    assert response.get_json()["stabilization"]["window_size"] == 5
    assert len(save_window.call_args.kwargs["images"]) == 5


def test_stabilized_recognition_route_rejects_mismatched_window_size():
    app = create_app()
    app.config.update(
        TESTING=True,
        RECOGNITION_STABILITY_WINDOW_SIZE=5,
    )

    response = authenticate_test_request(
        app,
        "post",
        f"/api/practice/sessions/{SESSION_ID}/recognitions/stabilized",
        {"data": {}, "content_type": "multipart/form-data"},
    )

    assert response.status_code == 400
    assert "configured stability window (5)" in response.get_json()["message"]


def test_authenticated_recognition_accepts_exact_21_point_payload():
    app = create_app()
    app.config.update(TESTING=True)
    landmarks = [[0.1, 0.2, 0.3] for _ in range(21)]
    expected_result = {
        "outcome": "correct",
        "recognition": {"status": "recognized", "predicted_mudra": "Pathaka"},
        "saved_result": {"id": "recognition-id"},
    }

    with patch(
        "app.routes.practice_routes.save_practice_recognition",
        return_value=expected_result,
    ) as save_result:
        response = authenticate_test_request(
            app,
            "post",
            f"/api/practice/sessions/{SESSION_ID}/recognitions",
            {"json": {"landmarks": landmarks, "detected_hand_count": 1}},
        )

    assert response.status_code == 201
    assert response.get_json()["outcome"] == "correct"
    save_result.assert_called_once_with(
        session_id=SESSION_ID,
        user_id=USER_ID,
        landmarks=landmarks,
        detected_hand_count=1,
    )


def test_recognition_rejects_invalid_landmark_payload():
    app = create_app()
    app.config.update(TESTING=True)

    response = authenticate_test_request(
        app,
        "post",
        f"/api/practice/sessions/{SESSION_ID}/recognitions",
        {"json": {"landmarks": [[0.1, 0.2, 0.3] for _ in range(20)]}},
    )

    assert response.status_code == 400
    assert response.get_json()["message"] == "Exactly 21 landmarks are required."


def test_recognition_invalid_session_returns_404():
    from app.services.recognition_result_service import SessionNotFoundError

    app = create_app()
    app.config.update(TESTING=True)
    landmarks = [[0.1, 0.2, 0.3] for _ in range(21)]

    with patch(
        "app.routes.practice_routes.save_practice_recognition",
        side_effect=SessionNotFoundError("Practice session not found."),
    ):
        response = authenticate_test_request(
            app,
            "post",
            f"/api/practice/sessions/{SESSION_ID}/recognitions",
            {"json": {"landmarks": landmarks}},
        )

    assert response.status_code == 404
    assert response.get_json()["message"] == "Practice session not found."


def test_expired_authentication_returns_distinct_401(monkeypatch):
    import jwt

    app = create_app()
    app.config.update(TESTING=True)
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")

    with patch(
        "app.middleware.auth_middleware.PyJWKClient"
    ) as mock_jwks, patch(
        "app.middleware.auth_middleware.jwt.decode",
        side_effect=jwt.ExpiredSignatureError,
    ):
        signing_key = mock_jwks.return_value.get_signing_key_from_jwt.return_value
        signing_key.key = "test-key"
        signing_key.algorithm_name = "ES256"
        with app.test_client() as client:
            response = client.post(
                f"/api/practice/sessions/{SESSION_ID}/recognitions",
                headers={"Authorization": "Bearer expired-test-token"},
                json={"landmarks": [[0.1, 0.2, 0.3] for _ in range(21)]},
            )

    assert response.status_code == 401
    assert response.get_json()["message"] == "Access token has expired."
