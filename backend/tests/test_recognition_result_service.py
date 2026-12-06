from datetime import datetime
from unittest.mock import patch
from uuid import uuid4

import pytest

from app.services.recognition_result_service import (
    SessionNotActiveError,
    SessionNotFoundError,
    save_practice_recognition,
)


USER_ID = str(uuid4())
SESSION_ID = str(uuid4())
TARGET_MUDRA_ID = 5
PREDICTED_MUDRA_ID = 5


def learning_session(status="active", target_id=TARGET_MUDRA_ID):
    return (
        SESSION_ID,
        USER_ID,
        "learning",
        target_id,
        datetime.now(),
        None,
        status,
    )


def free_practice_session(status="active"):
    return (
        SESSION_ID,
        USER_ID,
        "free_practice",
        None,
        datetime.now(),
        None,
        status,
    )


def saved_result(predicted_id=PREDICTED_MUDRA_ID, details=None):
    details = details or {}
    return (
        str(uuid4()),
        SESSION_ID,
        predicted_id,
        0.995,
        "Finger feedback.",
        details,
        datetime.now(),
        details.get("outcome", "correct"),
    )


def mock_recognition(predicted_id=PREDICTED_MUDRA_ID, name="Pataka"):
    return {
        "status": "recognized",
        "message": "Mudra recognized successfully.",
        "predicted_mudra": name,
        "mudra_id": predicted_id,
        "similarity_score": 0.995,
        "matches": [],
    }


def mock_feedback(name="Pataka"):
    return {
        "status": "success",
        "reliability": "limited",
        "mudra_name": name,
        "message": "Finger feedback.",
        "finger_feedback": {"thumb": {"status": "close"}},
    }


@patch("app.services.recognition_result_service.save_recognition_result")
@patch("app.services.recognition_result_service.generate_feedback")
@patch("app.services.recognition_result_service.recognize_from_landmarks")
@patch("app.services.recognition_result_service.get_mudra_by_id")
@patch("app.services.recognition_result_service.get_practice_session")
def test_learning_correct_prediction(
    get_session,
    get_mudra,
    recognize,
    generate_feedback,
    save_result,
):
    get_session.return_value = learning_session()
    get_mudra.return_value = {"id": TARGET_MUDRA_ID, "name": "Pataka"}
    recognize.return_value = mock_recognition()
    generate_feedback.return_value = mock_feedback()

    def capture_save(**kwargs):
        return saved_result(PREDICTED_MUDRA_ID, kwargs["feedback_details"])

    save_result.side_effect = capture_save

    result = save_practice_recognition(
        SESSION_ID, USER_ID, [[0.1, 0.2, 0.3]] * 21
    )

    assert result["practice"]["target_matched"] is True
    assert result["practice"]["feedback_reliability"] == "limited"
    generate_feedback.assert_called_once_with({
        "mudra_name": "Pataka",
        "landmarks": [[0.1, 0.2, 0.3]] * 21,
    })
    details = save_result.call_args.kwargs["feedback_details"]
    assert details["practice_mode"] == "learning"
    assert details["target_mudra_id"] == TARGET_MUDRA_ID
    assert details["target_mudra_name"] == "Pataka"
    assert details["detected_mudra_name"] == "Pataka"
    assert details["detected_hand_count"] == 1
    assert details["required_hand_count"] == 1
    assert details["target_matched"] is True
    assert details["outcome"] == "correct"
    assert result["outcome"] == "correct"


@patch("app.services.recognition_result_service.save_recognition_result")
@patch("app.services.recognition_result_service.generate_feedback")
@patch("app.services.recognition_result_service.recognize_from_landmarks")
@patch("app.services.recognition_result_service.get_mudra_by_id")
@patch("app.services.recognition_result_service.get_practice_session")
def test_learning_incorrect_prediction(
    get_session,
    get_mudra,
    recognize,
    generate_feedback,
    save_result,
):
    get_session.return_value = learning_session()
    get_mudra.return_value = {"id": TARGET_MUDRA_ID, "name": "Pataka"}
    recognize.return_value = mock_recognition(predicted_id=7, name="Tripataka")
    generate_feedback.return_value = mock_feedback("Pataka")
    save_result.side_effect = lambda **kwargs: saved_result(
        7, kwargs["feedback_details"]
    )

    result = save_practice_recognition(
        SESSION_ID, USER_ID, [[0.1, 0.2, 0.3]] * 21
    )

    assert result["practice"]["target_matched"] is False
    assert save_result.call_args.kwargs["feedback_details"]["target_matched"] is False
    assert result["outcome"] == "incorrect"


@patch("app.services.recognition_result_service.save_recognition_result")
@patch("app.services.recognition_result_service.generate_feedback")
@patch("app.services.recognition_result_service.recognize_from_landmarks")
@patch("app.services.recognition_result_service.get_mudra_by_id")
@patch("app.services.recognition_result_service.get_practice_session")
def test_learning_uncertain_prediction_is_not_marked_correct(
    get_session,
    get_mudra,
    recognize,
    generate_feedback,
    save_result,
):
    get_session.return_value = learning_session()
    get_mudra.return_value = {"id": TARGET_MUDRA_ID, "name": "Pataka"}
    recognize.return_value = {
        "status": "uncertain",
        "message": "Gesture could not be recognized confidently.",
        "predicted_mudra": "Pataka",
        "mudra_id": TARGET_MUDRA_ID,
        "similarity_score": 0.950,
        "matches": [],
    }
    generate_feedback.return_value = mock_feedback("Pataka")
    save_result.side_effect = lambda **kwargs: saved_result(
        TARGET_MUDRA_ID, kwargs["feedback_details"]
    )

    result = save_practice_recognition(
        SESSION_ID, USER_ID, [[0.1, 0.2, 0.3]] * 21
    )

    assert result["practice"]["target_matched"] is None
    assert save_result.call_args.kwargs["feedback_details"]["target_matched"] is None
    assert result["outcome"] == "uncertain"


@patch("app.services.recognition_result_service.save_recognition_result")
@patch("app.services.recognition_result_service.generate_feedback")
@patch("app.services.recognition_result_service.recognize_from_landmarks")
@patch("app.services.recognition_result_service.get_mudra_by_id")
@patch("app.services.recognition_result_service.get_practice_session")
def test_learning_no_prediction(
    get_session,
    get_mudra,
    recognize,
    generate_feedback,
    save_result,
):
    get_session.return_value = learning_session()
    get_mudra.return_value = {"id": TARGET_MUDRA_ID, "name": "Pataka"}
    recognize.return_value = {
        "status": "no_matches",
        "message": "No reference mudra matches were found.",
        "matches": [],
    }
    generate_feedback.return_value = mock_feedback("Pataka")
    save_result.side_effect = lambda **kwargs: saved_result(
        None, kwargs["feedback_details"]
    )

    result = save_practice_recognition(
        SESSION_ID, USER_ID, [[0.1, 0.2, 0.3]] * 21
    )

    assert result["practice"]["target_matched"] is None
    details = save_result.call_args.kwargs["feedback_details"]
    assert details["target_matched"] is None
    assert details["feedback_mudra_name"] == "Pataka"


@patch("app.services.recognition_result_service.save_recognition_result")
@patch("app.services.recognition_result_service.generate_feedback")
@patch("app.services.recognition_result_service.recognize_from_landmarks")
@patch("app.services.recognition_result_service.get_mudra_by_id")
@patch("app.services.recognition_result_service.get_practice_session")
def test_learning_feedback_always_uses_selected_target(
    get_session,
    get_mudra,
    recognize,
    generate_feedback,
    save_result,
):
    get_session.return_value = learning_session(target_id=5)
    get_mudra.return_value = {"id": 5, "name": "Pataka"}
    recognize.return_value = mock_recognition(predicted_id=7, name="Tripataka")
    generate_feedback.return_value = mock_feedback("Pataka")
    save_result.side_effect = lambda **kwargs: saved_result(
        7, kwargs["feedback_details"]
    )

    save_practice_recognition(SESSION_ID, USER_ID, [[0.1, 0.2, 0.3]] * 21)

    generate_feedback.assert_called_once()
    assert generate_feedback.call_args.args[0]["mudra_name"] == "Pataka"
    assert save_result.call_args.kwargs["feedback_details"]["feedback_mudra_name"] == "Pataka"


@patch("app.services.recognition_result_service.save_recognition_result")
@patch("app.services.recognition_result_service.generate_feedback")
@patch("app.services.recognition_result_service.recognize_from_landmarks")
@patch("app.services.recognition_result_service.get_mudra_by_id")
@patch("app.services.recognition_result_service.get_practice_session")
def test_free_practice_feedback_uses_prediction(
    get_session,
    get_mudra,
    recognize,
    generate_feedback,
    save_result,
):
    get_session.return_value = free_practice_session()
    recognize.return_value = mock_recognition(predicted_id=7, name="Tripataka")
    generate_feedback.return_value = mock_feedback("Tripataka")
    save_result.side_effect = lambda **kwargs: saved_result(
        7, kwargs["feedback_details"]
    )

    result = save_practice_recognition(
        SESSION_ID, USER_ID, [[0.1, 0.2, 0.3]] * 21
    )

    assert result["practice"]["target_matched"] is None
    generate_feedback.assert_called_once_with({
        "mudra_name": "Tripataka",
        "landmarks": [[0.1, 0.2, 0.3]] * 21,
    })
    get_mudra.assert_not_called()


@patch("app.services.recognition_result_service.save_recognition_result")
@patch("app.services.recognition_result_service.generate_feedback")
@patch("app.services.recognition_result_service.recognize_from_landmarks")
@patch("app.services.recognition_result_service.get_mudra_by_id")
@patch("app.services.recognition_result_service.get_practice_session")
def test_free_practice_no_prediction(
    get_session,
    get_mudra,
    recognize,
    generate_feedback,
    save_result,
):
    get_session.return_value = free_practice_session()
    recognize.return_value = {
        "status": "no_hand_detected",
        "message": "No hand landmarks were provided.",
    }
    save_result.side_effect = lambda **kwargs: saved_result(
        None, kwargs["feedback_details"]
    )

    result = save_practice_recognition(
        SESSION_ID, USER_ID, None, detected_hand_count=0
    )

    assert result["practice"]["target_matched"] is None
    assert result["outcome"] == "no_hand_detected"
    generate_feedback.assert_not_called()
    recognize.assert_not_called()
    details = save_result.call_args.kwargs["feedback_details"]
    assert details["feedback_mudra_name"] is None
    assert details["finger_feedback"] == {}
    assert save_result.call_args.kwargs["outcome"] == "no_hand_detected"


@patch("app.services.recognition_result_service.get_practice_session")
def test_session_not_found(get_session):
    get_session.return_value = None

    with pytest.raises(SessionNotFoundError):
        save_practice_recognition(SESSION_ID, USER_ID, [])


@patch("app.services.recognition_result_service.get_practice_session")
def test_session_not_active(get_session):
    get_session.return_value = learning_session(status="completed")

    with pytest.raises(SessionNotActiveError):
        save_practice_recognition(SESSION_ID, USER_ID, [])


@patch("app.services.recognition_result_service.recognize_from_landmarks")
@patch("app.services.recognition_result_service.get_mudra_by_id")
@patch("app.services.recognition_result_service.get_practice_session")
def test_learning_requires_the_target_hand_count(
    get_session,
    get_mudra,
    recognize,
):
    from app.services.recognition_result_service import HandCountMismatchError

    get_session.return_value = learning_session()
    get_mudra.return_value = {
        "id": TARGET_MUDRA_ID,
        "name": "Pataka",
        "hands_required": 1,
    }

    with pytest.raises(HandCountMismatchError, match="1 visible hand"):
        save_practice_recognition(
            SESSION_ID,
            USER_ID,
            [[0.1, 0.2, 0.3]] * 21,
            detected_hand_count=2,
        )

    recognize.assert_not_called()


@patch("app.services.recognition_result_service.recognize_from_landmarks")
@patch("app.services.recognition_result_service.get_mudra_by_id")
@patch("app.services.recognition_result_service.get_practice_session")
def test_two_hand_target_is_not_classified_by_single_hand_model(
    get_session,
    get_mudra,
    recognize,
):
    from app.services.recognition_result_service import UnsupportedHandCountError

    get_session.return_value = learning_session()
    get_mudra.return_value = {
        "id": TARGET_MUDRA_ID,
        "name": "Pataka",
        "hands_required": 2,
    }

    with pytest.raises(UnsupportedHandCountError, match="single-hand"):
        save_practice_recognition(
            SESSION_ID,
            USER_ID,
            [[0.1, 0.2, 0.3]] * 21,
            detected_hand_count=2,
        )

    recognize.assert_not_called()


def test_invalid_uuid():
    with pytest.raises(ValueError, match="Invalid session or user ID"):
        save_practice_recognition("not-a-uuid", USER_ID, [])


@patch("app.services.recognition_result_service.save_recognition_result")
@patch("app.services.recognition_result_service.generate_feedback")
@patch("app.services.recognition_result_service.recognize_from_landmarks")
@patch("app.services.recognition_result_service.get_mudra_by_id")
@patch("app.services.recognition_result_service.get_practice_session")
def test_save_fails_if_session_is_no_longer_active(
    get_session,
    get_mudra,
    recognize,
    generate_feedback,
    save_result,
):
    get_session.return_value = learning_session()
    get_mudra.return_value = {"id": TARGET_MUDRA_ID, "name": "Pataka"}
    recognize.return_value = mock_recognition()
    generate_feedback.return_value = mock_feedback()
    save_result.return_value = None

    with pytest.raises(SessionNotActiveError, match="no longer active"):
        save_practice_recognition(
            SESSION_ID, USER_ID, [[0.1, 0.2, 0.3]] * 21
        )


@pytest.mark.parametrize(
    ("practice_mode", "expected_outcome"),
    [
        ("learning", "correct"),
        ("free_practice", "recognized"),
    ],
)
@patch("app.services.recognition_result_service.save_recognition_result")
@patch("app.services.recognition_result_service.generate_feedback")
@patch("app.services.recognition_result_service.recognize_from_landmarks")
@patch("app.services.recognition_result_service.get_mudra_by_id")
@patch("app.services.recognition_result_service.get_practice_session")
def test_feedback_failure_does_not_block_recognition(
    get_session,
    get_mudra,
    recognize,
    generate_feedback,
    save_result,
    practice_mode,
    expected_outcome,
):
    get_session.return_value = (
        learning_session()
        if practice_mode == "learning"
        else free_practice_session()
    )
    get_mudra.return_value = {"id": TARGET_MUDRA_ID, "name": "Pataka"}
    recognize.return_value = mock_recognition()
    generate_feedback.side_effect = FileNotFoundError(
        "Feedback threshold file is missing."
    )
    save_result.side_effect = lambda **kwargs: saved_result(
        PREDICTED_MUDRA_ID,
        kwargs["feedback_details"],
    )

    result = save_practice_recognition(
        SESSION_ID,
        USER_ID,
        [[0.1, 0.2, 0.3]] * 21,
    )

    assert result["outcome"] == expected_outcome
    assert result["recognition"]["status"] == "recognized"
    assert result["recognition"]["predicted_mudra"] == "Pataka"
    assert result["feedback"]["status"] == "unavailable"
    assert result["feedback"]["finger_feedback"] == {}
    assert "recognition result is unaffected" in result["feedback"]["message"]
    assert result["practice"]["feedback_reliability"] == "unavailable"

    saved_details = save_result.call_args.kwargs["feedback_details"]
    assert saved_details["feedback_status"] == "unavailable"
    assert saved_details["finger_feedback"] == {}
    assert "temporarily unavailable" in save_result.call_args.kwargs["feedback"]
