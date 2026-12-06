
from app.database.db_connection import get_connection


def create_practice_session(user_id, mode, target_mudra_id=None):
    """Create one active practice session for an authenticated user."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM public.profiles WHERE id = %s FOR UPDATE;",
                (user_id,)
            )
            cur.execute(
                """
                UPDATE public.practice_sessions
                SET status = 'cancelled',
                    ended_at = NOW()
                WHERE user_id = %s AND status = 'active';
                """,
                (user_id,)
            )
            cur.execute(
                """
                INSERT INTO public.practice_sessions (
                    user_id, mode, target_mudra_id
                )
                VALUES (%s, %s, %s)
                RETURNING id, user_id, mode, target_mudra_id,
                          started_at, ended_at, status;
                """,
                (user_id, mode, target_mudra_id)
            )
            session = cur.fetchone()

        conn.commit()
        return session

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_user_practice_sessions(user_id):
    """Retrieve practice sessions belonging to one user."""

    query = """
        SELECT id, user_id, mode, target_mudra_id,
               started_at, ended_at, status
        FROM practice_sessions
        WHERE user_id = %s
        ORDER BY started_at DESC;
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(query, (user_id,))
            return cur.fetchall()

    finally:
        conn.close()


def get_practice_session(session_id, user_id):
    """Retrieve one session only if it belongs to the user."""

    query = """
        SELECT id, user_id, mode, target_mudra_id,
               started_at, ended_at, status
        FROM practice_sessions
        WHERE id = %s AND user_id = %s;
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(query, (session_id, user_id))
            return cur.fetchone()

    finally:
        conn.close()


def complete_practice_session(session_id, user_id):
    """Complete an active practice session owned by the user."""

    query = """
        UPDATE practice_sessions
        SET status = 'completed',
            ended_at = NOW()
        WHERE id = %s
          AND user_id = %s
          AND status = 'active'
        RETURNING id, user_id, mode, target_mudra_id,
                  started_at, ended_at, status;
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(query, (session_id, user_id))
            session = cur.fetchone()

        conn.commit()
        return session

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def cancel_practice_session(session_id, user_id):
    """Cancel an active practice session owned by the user."""

    query = """
        UPDATE practice_sessions
        SET status = 'cancelled',
            ended_at = NOW()
        WHERE id = %s
          AND user_id = %s
          AND status = 'active'
        RETURNING id, user_id, mode, target_mudra_id,
                  started_at, ended_at, status;
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(query, (session_id, user_id))
            session = cur.fetchone()

        conn.commit()
        return session

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
