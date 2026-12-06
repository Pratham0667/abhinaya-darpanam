from psycopg2.extras import Json

from app.database.db_connection import get_connection


def save_recognition_result(
    session_id,
    user_id,
    predicted_mudra_id,
    similarity_score,
    outcome,
    feedback,
    feedback_details
):
    """
    Save a recognition result only when the session belongs
    to the authenticated user and is still active.
    """

    query = """
        INSERT INTO public.recognition_results (
            session_id,
            predicted_mudra_id,
            similarity_score,
            outcome,
            feedback,
            feedback_details
        )
        SELECT
            %s, %s, %s, %s, %s, %s
        FROM public.practice_sessions
        WHERE id = %s
          AND user_id = %s
          AND status = 'active'
        RETURNING
            id,
            session_id,
            predicted_mudra_id,
            similarity_score,
            feedback,
            feedback_details,
            created_at,
            outcome;
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (
                    session_id,
                    predicted_mudra_id,
                    similarity_score,
                    outcome,
                    feedback,
                    Json(feedback_details),
                    session_id,
                    user_id
                )
            )

            result = cur.fetchone()

        conn.commit()
        return result

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_practice_recognition_results(session_id, user_id):
    """Retrieve recognition results for an owned active or completed session."""

    query = """
        SELECT
            rr.id,
            rr.session_id,
            rr.predicted_mudra_id,
            rr.similarity_score,
            rr.feedback,
            rr.feedback_details,
            rr.created_at,
            rr.outcome,
            ps.mode,
            ps.target_mudra_id,
            target.name AS target_mudra_name,
            CASE
                WHEN rr.outcome IN ('correct', 'incorrect', 'recognized')
                    THEN COALESCE(
                        rr.feedback_details->>'detected_mudra_name',
                        detected.name
                    )
                ELSE NULL
            END AS detected_mudra_name
        FROM public.recognition_results rr
        JOIN public.practice_sessions ps
          ON ps.id = rr.session_id
        LEFT JOIN public.mudras target
          ON target.id = ps.target_mudra_id
        LEFT JOIN public.mudras detected
          ON detected.id = rr.predicted_mudra_id
        WHERE rr.session_id = %s
          AND ps.user_id = %s
        ORDER BY rr.created_at ASC;
    """

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(query, (session_id, user_id))
            return cur.fetchall()

    finally:
        conn.close()
