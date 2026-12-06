from datetime import datetime
from unittest.mock import call, patch
from uuid import uuid4

import pytest

from app.services.practice_service import (
    SessionStateConflictError,
    cancel_practice,
    finish_practice_session,
)
from app.models.practice_model import create_practice_session


USER_ID = str(uuid4())
SESSION_ID = str(uuid4())


def practice_session(status):
    return (
        SESSION_ID,
        USER_ID,
        "free_practice",
        None,
        datetime.now(),
        datetime.now() if status != "active" else None,
        status,
    )


@patch("app.models.practice_model.get_connection")
def test_new_session_serializes_and_closes_previous_active_sessions(get_connection):
    connection = get_connection.return_value
    cursor = connection.cursor.return_value.__enter__.return_value
    created = practice_session("active")
    cursor.fetchone.return_value = created

    result = create_practice_session(USER_ID, "free_practice")

    statements = [call.args[0] for call in cursor.execute.call_args_list]
    profile_lock = next(i for i, sql in enumerate(statements) if "FOR UPDATE" in sql)
    cancel_active = next(
        i for i, sql in enumerate(statements)
        if "UPDATE public.practice_sessions" in sql and "status = 'cancelled'" in sql
    )
    insert_session = next(
        i for i, sql in enumerate(statements)
        if "INSERT INTO public.practice_sessions" in sql
    )
    assert profile_lock < cancel_active < insert_session
    assert result == created
    connection.commit.assert_called_once()
    connection.close.assert_called_once()


@patch("app.services.practice_service.get_practice_session")
@patch("app.services.practice_service.cancel_practice_session")
def test_cancel_is_idempotent_for_cancelled_session(cancel_model, get_session):
    cancelled = practice_session("cancelled")
    get_session.return_value = cancelled

    result = cancel_practice(SESSION_ID, USER_ID)

    assert result == cancelled
    cancel_model.assert_not_called()


@patch("app.services.practice_service.get_practice_session")
@patch("app.services.practice_service.cancel_practice_session")
def test_cancel_race_returns_cancelled_state_without_400(
    cancel_model,
    get_session,
):
    cancelled = practice_session("cancelled")
    get_session.side_effect = [practice_session("active"), cancelled]
    cancel_model.return_value = None

    result = cancel_practice(SESSION_ID, USER_ID)

    assert result == cancelled
    cancel_model.assert_called_once_with(SESSION_ID, USER_ID)


@patch("app.services.practice_service.get_practice_session")
@patch("app.services.practice_service.complete_practice_session")
def test_complete_is_idempotent_for_completed_session(complete_model, get_session):
    completed = practice_session("completed")
    get_session.return_value = completed

    result = finish_practice_session(SESSION_ID, USER_ID)

    assert result == completed
    complete_model.assert_not_called()


@patch("app.services.practice_service.get_practice_session")
def test_cancel_does_not_change_completed_session(get_session):
    get_session.return_value = practice_session("completed")

    with pytest.raises(SessionStateConflictError, match="cancelled"):
        cancel_practice(SESSION_ID, USER_ID)


@patch("app.services.practice_service.get_practice_session")
def test_complete_does_not_change_cancelled_session(get_session):
    get_session.return_value = practice_session("cancelled")

    with pytest.raises(SessionStateConflictError, match="completed"):
        finish_practice_session(SESSION_ID, USER_ID)
