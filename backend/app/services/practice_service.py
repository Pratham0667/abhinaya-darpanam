
from uuid import UUID

from app.models.practice_model import (
    create_practice_session,
    get_user_practice_sessions,
    get_practice_session,
    complete_practice_session,
    cancel_practice_session,
)
from app.database.db_connection import get_connection


class SessionStateConflictError(Exception):
    pass


def validate_user_id(user_id):
    try:
        return str(UUID(str(user_id)))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid authenticated user ID.")


def validate_session_id(session_id):
    try:
        return str(UUID(str(session_id)))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid practice session ID.")


def validate_target_mudra(target_mudra_id):
    if isinstance(target_mudra_id, bool):
        raise ValueError("A valid target mudra ID is required.")

    try:
        mudra_id = int(target_mudra_id)
    except (ValueError, TypeError):
        raise ValueError("A valid target mudra ID is required.")

    if mudra_id <= 0:
        raise ValueError("A valid target mudra ID is required.")

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM mudras WHERE id = %s;",
                (mudra_id,)
            )
            exists = cur.fetchone()

    finally:
        conn.close()

    if not exists:
        raise ValueError("The specified mudra does not exist.")

    return mudra_id


def start_practice_session(user_id, mode, target_mudra_id=None):
    user_id = validate_user_id(user_id)

    if mode not in ("learning", "free_practice"):
        raise ValueError("Mode must be learning or free_practice.")

    if mode == "learning":
        if target_mudra_id is None:
            raise ValueError("Target mudra is required for learning mode.")

        target_mudra_id = validate_target_mudra(target_mudra_id)

    elif target_mudra_id is not None:
        raise ValueError(
            "Target mudra must not be provided for free practice mode."
        )

    return create_practice_session(
        user_id,
        mode,
        target_mudra_id
    )


def list_practice_sessions(user_id):
    user_id = validate_user_id(user_id)
    return get_user_practice_sessions(user_id)


def finish_practice_session(session_id, user_id):
    session_id = validate_session_id(session_id)
    user_id = validate_user_id(user_id)

    session = get_practice_session(session_id, user_id)

    if not session:
        return None

    if session[6] == "completed":
        return session

    if session[6] != "active":
        raise SessionStateConflictError(
            "Only active practice sessions can be completed."
        )

    updated = complete_practice_session(session_id, user_id)
    if updated is not None:
        return updated

    session = get_practice_session(session_id, user_id)
    if session is None:
        return None
    if session[6] == "completed":
        return session
    raise SessionStateConflictError(
        "Only active practice sessions can be completed."
    )


def cancel_practice(session_id, user_id):
    """Cancel an active practice session for the authenticated user."""
    session_id = validate_session_id(session_id)
    user_id = validate_user_id(user_id)

    session = get_practice_session(session_id, user_id)

    if not session:
        return None

    if session[6] == "cancelled":
        return session

    if session[6] != "active":
        raise SessionStateConflictError(
            "Only active practice sessions can be cancelled."
        )

    updated = cancel_practice_session(session_id, user_id)
    if updated is not None:
        return updated

    session = get_practice_session(session_id, user_id)
    if session is None:
        return None
    if session[6] == "cancelled":
        return session
    raise SessionStateConflictError(
        "Only active practice sessions can be cancelled."
    )

