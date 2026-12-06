
from app.utils.validators import validate_landmarks_payload


def test_rejects_missing_landmarks():
    payload = {}

    assert validate_landmarks_payload(payload) is not None


def test_rejects_incomplete_landmarks():
    payload = {"landmarks": [[0.1, 0.2, 0.0]]}

    assert validate_landmarks_payload(
        payload,
        require_complete=False
    ) is not None
