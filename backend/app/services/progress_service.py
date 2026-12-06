from datetime import timedelta

from app.database.db_connection import get_connection


def _calculate_streak(practice_dates, current_date):
    if not practice_dates:
        return 0

    unique_dates = sorted(set(practice_dates), reverse=True)
    if unique_dates[0] < current_date - timedelta(days=1):
        return 0

    streak = 0
    expected_date = unique_dates[0]
    for practice_date in unique_dates:
        if practice_date == expected_date:
            streak += 1
            expected_date -= timedelta(days=1)
        elif practice_date < expected_date:
            break
    return streak


def _calculate_learning_accuracy(correct, incorrect, uncertain, no_hand):
    correct = correct or 0
    incorrect = incorrect or 0
    evaluable = correct + incorrect
    return {
        "evaluable_attempts": evaluable,
        "correct_attempts": correct,
        "incorrect_attempts": incorrect,
        "uncertain_attempts": uncertain or 0,
        "no_hand_detected_attempts": no_hand or 0,
        "accuracy_percentage": (
            round(correct * 100 / evaluable, 2) if evaluable else None
        ),
    }


def get_user_progress(user_id):
    """Return statistics and recent persisted attempts for one user."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_sessions,
                    COUNT(*) FILTER (WHERE status = 'completed')
                        AS completed_sessions,
                    COUNT(*) FILTER (WHERE status = 'active')
                        AS active_sessions,
                    COUNT(*) FILTER (WHERE status = 'cancelled')
                        AS cancelled_sessions,
                    COALESCE(SUM(EXTRACT(EPOCH FROM (
                        COALESCE(ended_at, NOW()) - started_at
                    ))), 0) AS total_practice_seconds
                FROM public.practice_sessions
                WHERE user_id = %s;
                """,
                (user_id,),
            )
            sessions = cur.fetchone()

            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_attempts,
                    COUNT(*) FILTER (WHERE rr.outcome = 'correct')
                        AS correct_attempts,
                    COUNT(*) FILTER (WHERE rr.outcome = 'incorrect')
                        AS incorrect_attempts,
                    COUNT(*) FILTER (WHERE rr.outcome = 'uncertain')
                        AS uncertain_attempts,
                    COUNT(*) FILTER (WHERE rr.outcome = 'no_hand_detected')
                        AS no_hand_detected_attempts,
                    COUNT(*) FILTER (WHERE rr.outcome = 'recognized')
                        AS recognized_attempts,
                    AVG(rr.similarity_score) FILTER (
                        WHERE rr.similarity_score BETWEEN 0 AND 1
                    ) AS average_similarity_score
                FROM public.recognition_results rr
                JOIN public.practice_sessions ps ON ps.id = rr.session_id
                WHERE ps.user_id = %s;
                """,
                (user_id,),
            )
            attempts = cur.fetchone()

            cur.execute(
                """
                SELECT COUNT(DISTINCT mudra_id)
                FROM (
                    SELECT ps.target_mudra_id AS mudra_id
                    FROM public.practice_sessions ps
                    WHERE ps.user_id = %s
                      AND ps.target_mudra_id IS NOT NULL
                      AND EXISTS (
                          SELECT 1
                          FROM public.recognition_results rr
                          WHERE rr.session_id = ps.id
                      )
                    UNION
                    SELECT rr.predicted_mudra_id AS mudra_id
                    FROM public.recognition_results rr
                    JOIN public.practice_sessions ps ON ps.id = rr.session_id
                    WHERE ps.user_id = %s
                      AND rr.outcome IN (
                          'correct', 'incorrect', 'recognized'
                      )
                      AND rr.predicted_mudra_id IS NOT NULL
                ) AS practised_mudras;
                """,
                (user_id, user_id),
            )
            mudras_practised = cur.fetchone()[0]

            cur.execute(
                """
                SELECT
                    COUNT(*) FILTER (WHERE rr.outcome = 'correct'),
                    COUNT(*) FILTER (WHERE rr.outcome = 'incorrect'),
                    COUNT(*) FILTER (WHERE rr.outcome = 'uncertain'),
                    COUNT(*) FILTER (WHERE rr.outcome = 'no_hand_detected')
                FROM public.recognition_results rr
                JOIN public.practice_sessions ps ON ps.id = rr.session_id
                WHERE ps.user_id = %s
                  AND ps.mode = 'learning';
                """,
                (user_id,),
            )
            learning_counts = cur.fetchone()
            learning_accuracy = _calculate_learning_accuracy(
                *learning_counts
            )

            cur.execute(
                """
                SELECT
                    DATE(rr.created_at) AS practice_date,
                    COUNT(*) FILTER (
                        WHERE rr.outcome IN ('correct', 'incorrect')
                    ) AS evaluable_attempts,
                    COUNT(*) FILTER (WHERE rr.outcome = 'correct')
                        AS correct_attempts,
                    COUNT(*) FILTER (WHERE rr.outcome = 'uncertain')
                        AS uncertain_attempts,
                    COUNT(*) FILTER (
                        WHERE rr.outcome = 'no_hand_detected'
                    ) AS no_hand_detected_attempts
                FROM public.recognition_results rr
                JOIN public.practice_sessions ps ON ps.id = rr.session_id
                WHERE ps.user_id = %s
                  AND ps.mode = 'learning'
                GROUP BY DATE(rr.created_at)
                ORDER BY practice_date;
                """,
                (user_id,),
            )
            accuracy_rows = cur.fetchall()

            cur.execute(
                """
                SELECT DISTINCT rr.created_at::date
                FROM public.recognition_results rr
                JOIN public.practice_sessions ps ON ps.id = rr.session_id
                WHERE ps.user_id = %s
                ORDER BY rr.created_at::date DESC;
                """,
                (user_id,),
            )
            practice_dates = [row[0] for row in cur.fetchall()]
            cur.execute("SELECT CURRENT_DATE;")
            practice_streak = _calculate_streak(practice_dates, cur.fetchone()[0])

            cur.execute(
                """
                SELECT
                    rr.id,
                    rr.session_id,
                    rr.created_at,
                    ps.mode,
                    ps.target_mudra_id,
                    target.name AS target_mudra_name,
                    CASE
                        WHEN rr.outcome IN (
                            'correct', 'incorrect', 'recognized'
                        )
                            THEN COALESCE(
                                rr.feedback_details->>'detected_mudra_name',
                                detected.name
                            )
                        ELSE NULL
                    END AS detected_mudra_name,
                    rr.similarity_score,
                    rr.outcome,
                    rr.feedback,
                    ps.status AS session_status
                FROM public.recognition_results rr
                JOIN public.practice_sessions ps ON ps.id = rr.session_id
                LEFT JOIN public.mudras target
                    ON target.id = ps.target_mudra_id
                LEFT JOIN public.mudras detected
                    ON detected.id = rr.predicted_mudra_id
                WHERE ps.user_id = %s
                ORDER BY rr.created_at DESC
                LIMIT 50;
                """,
                (user_id,),
            )
            attempt_rows = cur.fetchall()

            cur.execute(
                """
                SELECT
                    ps.id,
                    ps.mode,
                    ps.target_mudra_id,
                    target.name,
                    ps.started_at,
                    ps.ended_at,
                    ps.status,
                    attempts.recognition_attempts,
                    CASE
                        WHEN latest.outcome IN (
                            'correct', 'incorrect', 'recognized'
                        )
                            THEN COALESCE(
                                latest.feedback_details->>'detected_mudra_name',
                                detected.name
                            )
                        ELSE NULL
                    END AS detected_mudra_name,
                    latest.outcome,
                    latest.similarity_score,
                    latest.feedback,
                    latest.created_at
                FROM public.practice_sessions ps
                LEFT JOIN public.mudras target ON target.id = ps.target_mudra_id
                LEFT JOIN LATERAL (
                    SELECT COUNT(*) AS recognition_attempts
                    FROM public.recognition_results rr
                    WHERE rr.session_id = ps.id
                ) attempts ON TRUE
                LEFT JOIN LATERAL (
                    SELECT rr.predicted_mudra_id, rr.similarity_score, rr.feedback,
                           rr.feedback_details, rr.created_at, rr.outcome
                    FROM public.recognition_results rr
                    WHERE rr.session_id = ps.id
                    ORDER BY rr.created_at DESC
                    LIMIT 1
                ) latest ON TRUE
                LEFT JOIN public.mudras detected
                    ON detected.id = latest.predicted_mudra_id
                WHERE ps.user_id = %s
                  AND attempts.recognition_attempts > 0
                ORDER BY COALESCE(latest.created_at, ps.started_at) DESC
                LIMIT 10;
                """,
                (user_id,),
            )
            session_rows = cur.fetchall()

        total_seconds = float(sessions[4] or 0)
        recent_attempts = [
            {
                "id": str(row[0]),
                "session_id": str(row[1]),
                "created_at": row[2].isoformat(),
                "mode": row[3],
                "target_mudra_id": row[4],
                "target_mudra_name": row[5],
                "detected_mudra_name": row[6],
                "similarity_score": (
                    float(row[7]) if row[7] is not None else None
                ),
                "outcome": row[8],
                "feedback": row[9],
                "session_status": row[10],
            }
            for row in attempt_rows
        ]
        recent_sessions = []
        for row in session_rows:
            outcome = row[9]
            recent_sessions.append({
                "id": str(row[0]),
                "mode": row[1],
                "target_mudra_id": row[2],
                "target_mudra_name": row[3],
                "started_at": row[4].isoformat(),
                "ended_at": row[5].isoformat() if row[5] else None,
                "session_status": row[6],
                "attempt_count": row[7],
                "detected_mudra_name": row[8],
                "recognition_status": (
                    "recognized"
                    if outcome in ("correct", "incorrect", "recognized")
                    else outcome
                ),
                "target_matched": (
                    True if outcome == "correct"
                    else False if outcome == "incorrect"
                    else None
                ),
                "outcome": outcome,
                "similarity_score": (
                    float(row[10]) if row[10] is not None else None
                ),
                "feedback": row[11],
                "last_attempt_at": row[12].isoformat() if row[12] else None,
            })

        accuracy_over_time = [
            {
                "date": row[0].isoformat(),
                "evaluable_attempts": row[1],
                "correct_attempts": row[2],
                "uncertain_attempts": row[3],
                "no_hand_detected_attempts": row[4],
                "accuracy_percentage": (
                    round(row[2] * 100 / row[1], 2) if row[1] else None
                ),
            }
            for row in accuracy_rows
        ]

        return {
            "summary": {
                "total_sessions": sessions[0],
                "completed_sessions": sessions[1],
                "active_sessions": sessions[2],
                "cancelled_sessions": sessions[3],
                "total_practice_seconds": round(total_seconds, 2),
                "total_practice_minutes": round(total_seconds / 60, 2),
                "mudras_practised": mudras_practised,
                "total_attempts": attempts[0],
                "total_recognition_attempts": attempts[0],
                "correct_attempts": attempts[1],
                "incorrect_attempts": attempts[2],
                "uncertain_attempts": attempts[3],
                "no_hand_detected_attempts": attempts[4],
                "recognized_attempts": attempts[5],
                "average_similarity_score": (
                    float(attempts[6]) if attempts[6] is not None else None
                ),
                "practice_streak_days": practice_streak,
            },
            "learning_accuracy": learning_accuracy,
            "accuracy_over_time": accuracy_over_time,
            "recent_attempts": recent_attempts,
            "recent_sessions": recent_sessions,
        }
    finally:
        conn.close()
