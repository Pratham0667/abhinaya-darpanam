
from datetime import date
from unittest.mock import patch

from app import create_app
from app.services.progress_service import (
    _calculate_learning_accuracy,
    _calculate_streak,
)


def test_learning_accuracy_excludes_uncertain_and_no_hand_attempts():
    result = _calculate_learning_accuracy(3, 1, 20, 9)

    assert result["evaluable_attempts"] == 4
    assert result["accuracy_percentage"] == 75.0
    assert result["uncertain_attempts"] == 20
    assert result["no_hand_detected_attempts"] == 9


def test_learning_accuracy_is_unavailable_without_evaluable_attempts():
    result = _calculate_learning_accuracy(0, 0, 4, 2)

    assert result["evaluable_attempts"] == 0
    assert result["accuracy_percentage"] is None


def test_progress_requires_authentication():
    app = create_app()
    app.config.update(TESTING=True)

    with app.test_client() as client:
        response = client.get("/api/progress")

    assert response.status_code == 401


def test_progress_returns_authenticated_user_data():
    app = create_app()
    app.config.update(TESTING=True)

    mock_progress = {
        "summary": {
            "total_sessions": 5,
            "completed_sessions": 4,
            "active_sessions": 1,
            "cancelled_sessions": 0,
            "total_practice_seconds": 1800.0,
            "total_practice_minutes": 30.0,
            "mudras_practised": 3,
            "practice_streak_days": 2
        },
        "learning_accuracy": {
            "evaluable_attempts": 10,
            "correct_attempts": 8,
            "uncertain_attempts": 2,
            "accuracy_percentage": 80.0
        },
        "recent_sessions": []
    }

    with patch(
        "app.routes.progress_routes.get_user_progress",
        return_value=mock_progress
    ), patch(
        "app.middleware.auth_middleware.PyJWKClient"
    ) as mock_jwks:

        mock_jwks.return_value.get_signing_key_from_jwt.return_value.key = (
            "test-key"
        )

        with patch(
            "app.middleware.auth_middleware.jwt.decode",
            return_value={
                "sub": "11111111-1111-1111-1111-111111111111",
                "aud": "authenticated"
            }
        ):

            with app.test_client() as client:
                response = client.get(
                    "/api/progress",
                    headers={
                        "Authorization": "Bearer test-token"
                    }
                )

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] == "success"
    assert data["progress"]["summary"]["total_sessions"] == 5
    assert data["progress"]["learning_accuracy"]["accuracy_percentage"] == 80.0


def test_progress_streak_with_consecutive_days():
    streak = _calculate_streak(
        [
            date(2026, 12, 5),
            date(2026, 12, 4),
            date(2026, 12, 3)
        ],
        date(2026, 12, 5)
    )

    assert streak == 3


def test_progress_streak_breaks_after_missed_day():
    streak = _calculate_streak(
        [
            date(2026, 12, 5),
            date(2026, 12, 3)
        ],
        date(2026, 12, 5)
    )

    assert streak == 1


def test_progress_streak_is_zero_when_last_practice_was_old():
    streak = _calculate_streak(
        [
            date(2026, 12, 2),
            date(2026, 12, 1)
        ],
        date(2026, 12, 5)
    )

    assert streak == 0


def test_progress_streak_counts_yesterday_as_active():
    streak = _calculate_streak(
        [
            date(2026, 12, 4),
            date(2026, 12, 3)
        ],
        date(2026, 12, 5)
    )

    assert streak == 2
