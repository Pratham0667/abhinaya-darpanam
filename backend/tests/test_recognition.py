
from unittest.mock import patch

from app.services.mudra_recognition import recognize_from_landmarks


def test_recognition_rejects_incomplete_landmarks(client):
    response = client.post(
        "/api/recognize",
        json={"landmarks": [[0.1, 0.2, 0.0]]}
    )

    assert response.status_code == 400


@patch(
    "app.services.mudra_recognition.find_nearest_mudra",
    return_value=[{
        "mudra_id": 19,
        "mudra_name": "Pathaka",
        "similarity_score": 0.9987,
    }],
)
def test_recognition_accepts_high_similarity(_nearest):
    landmarks = [[0.1 + index * 0.001, 0.2, 0.3] for index in range(21)]

    result = recognize_from_landmarks(landmarks)

    assert result["status"] == "recognized"
    assert result["predicted_mudra"] == "Pathaka"
    assert result["similarity_score"] == 0.9987


@patch(
    "app.services.mudra_recognition.find_nearest_mudra",
    return_value=[{
        "mudra_id": 19,
        "mudra_name": "Pathaka",
        "similarity_score": 0.9899,
    }],
)
def test_recognition_rejects_low_similarity_as_uncertain(_nearest):
    landmarks = [[0.1 + index * 0.001, 0.2, 0.3] for index in range(21)]

    result = recognize_from_landmarks(landmarks)

    assert result["status"] == "uncertain"
    assert result["predicted_mudra"] == "Pathaka"


def test_recognition_reports_missing_hand_without_prediction():
    result = recognize_from_landmarks(None)

    assert result["status"] == "no_hand_detected"
    assert result.get("predicted_mudra") is None
