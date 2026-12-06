from unittest.mock import MagicMock, patch

from app.models.recognition_result_model import save_recognition_result


def test_saving_recognition_persists_outcome_with_owner_guard():
    cursor = MagicMock()
    connection = MagicMock()
    connection.cursor.return_value.__enter__.return_value = cursor
    expected_result = ("result-id", "session-id", 19, 0.9987, "incorrect")
    cursor.fetchone.return_value = expected_result

    with patch(
        "app.models.recognition_result_model.get_connection",
        return_value=connection,
    ):
        result = save_recognition_result(
            session_id="session-id",
            user_id="user-id",
            predicted_mudra_id=19,
            similarity_score=0.9987,
            outcome="incorrect",
            feedback="Try again.",
            feedback_details={"outcome": "incorrect"},
        )

    query, parameters = cursor.execute.call_args.args
    assert "outcome" in query
    assert "AND user_id = %s" in query
    assert "AND status = 'active'" in query
    assert parameters[3] == "incorrect"
    assert result == expected_result
    connection.commit.assert_called_once()
