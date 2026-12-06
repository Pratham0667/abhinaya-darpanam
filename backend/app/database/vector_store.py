
from threading import Lock
from time import perf_counter
from weakref import WeakSet

import numpy as np
from pgvector.psycopg2 import register_vector

from app.database.db_connection import get_connection

_registered_connections = WeakSet()
_registration_lock = Lock()


def _register_vector_type(connection):
    with _registration_lock:
        if connection not in _registered_connections:
            register_vector(connection)
            _registered_connections.add(connection)


def cosine_distance_to_similarity(cosine_distance):
    """Convert pgvector cosine distance to a 0–1 cosine similarity score."""
    distance = float(cosine_distance)

    if not np.isfinite(distance):
        raise ValueError("Cosine distance contains an invalid value.")

    if distance < -1e-9 or distance > 2.0 + 1e-9:
        raise ValueError("Cosine distance must be between 0 and 2.")

    similarity = 1.0 - distance
    return round(float(max(0.0, min(1.0, similarity))), 12)


def search_similar_vectors(vector, limit=3, timings=None):
    """
    Find the closest training reference mudra vectors using cosine distance.

    Args:
        vector: Normalized 63-dimensional landmark vector.
        limit: Maximum number of matching samples to return.

    Returns:
        List of dictionaries containing mudra details and similarity scores.
    """

    if vector is None:
        raise ValueError("Input vector cannot be None.")

    query_vector = np.asarray(vector, dtype=np.float64)

    if query_vector.shape != (63,):
        raise ValueError("Expected a vector containing exactly 63 values.")

    if not np.isfinite(query_vector).all():
        raise ValueError("Input vector contains invalid numerical values.")

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    connection_started = perf_counter()
    connection = get_connection()
    if timings is not None:
        timings["connection_acquire_ms"] = round(
            (perf_counter() - connection_started) * 1000,
            2,
        )

    try:
        adapter_started = perf_counter()
        _register_vector_type(connection.connection)
        if timings is not None:
            timings["vector_adapter_ms"] = round(
                (perf_counter() - adapter_started) * 1000,
                2,
            )

        with connection.cursor() as cursor:
            query_started = perf_counter()
            cursor.execute(
                """
                SELECT
                    m.id AS mudra_id,
                    m.name AS mudra_name,
                    m.slug AS mudra_slug,
                    MIN(rs.embedding <=> %s) AS cosine_distance
                FROM public.reference_samples AS rs
                JOIN public.mudras AS m
                    ON m.id = rs.mudra_id
                WHERE rs.split = 'train'
                GROUP BY m.id, m.name, m.slug
                ORDER BY cosine_distance
                LIMIT %s;
                """,
                (query_vector, limit)
            )

            rows = cursor.fetchall()
            if timings is not None:
                timings["vector_query_ms"] = round(
                    (perf_counter() - query_started) * 1000,
                    2,
                )
                timings["nearest_mudras_returned"] = len(rows)

        connection.commit()

        results = []

        for row in rows:
            distance = float(row[3])
            similarity_score = cosine_distance_to_similarity(distance)

            results.append({
                "mudra_id": row[0],
                "mudra_name": row[1],
                "mudra_slug": row[2],
                "similarity_score": similarity_score,
            })

        return results

    finally:
        release_started = perf_counter()
        connection.close()
        if timings is not None:
            timings["connection_release_ms"] = round(
                (perf_counter() - release_started) * 1000,
                2,
            )


def search_similar_vectors_batch(vectors, limit=3, timings=None):
    """Search several landmark vectors in one database round trip."""
    if not isinstance(vectors, (list, tuple)) or not vectors:
        raise ValueError("At least one input vector is required.")
    if len(vectors) > 9:
        raise ValueError("A maximum of nine input vectors is supported.")
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    query_vectors = []
    for vector in vectors:
        query_vector = np.asarray(vector, dtype=np.float64)
        if query_vector.shape != (63,):
            raise ValueError("Expected each vector to contain exactly 63 values.")
        if not np.isfinite(query_vector).all():
            raise ValueError("Input vector contains invalid values.")
        query_vectors.append(query_vector)

    value_rows = ", ".join(
        f"({index}, %s::vector)"
        for index in range(len(query_vectors))
    )
    query = f"""
        WITH input_frames(frame_index, embedding) AS (
            VALUES {value_rows}
        ),
        class_distances AS (
            SELECT
                input_frames.frame_index,
                m.id AS mudra_id,
                m.name AS mudra_name,
                m.slug AS mudra_slug,
                MIN(rs.embedding <=> input_frames.embedding) AS cosine_distance
            FROM input_frames
            CROSS JOIN public.reference_samples AS rs
            JOIN public.mudras AS m
                ON m.id = rs.mudra_id
            WHERE rs.split = 'train'
            GROUP BY
                input_frames.frame_index,
                m.id,
                m.name,
                m.slug
        ),
        ranked_mudras AS (
            SELECT
                *,
                ROW_NUMBER() OVER (
                    PARTITION BY frame_index
                    ORDER BY cosine_distance, mudra_id
                ) AS mudra_rank
            FROM class_distances
        )
        SELECT
            frame_index,
            mudra_id,
            mudra_name,
            mudra_slug,
            cosine_distance
        FROM ranked_mudras
        WHERE mudra_rank <= %s
        ORDER BY frame_index, mudra_rank;
    """

    connection_started = perf_counter()
    connection = get_connection()
    if timings is not None:
        timings["connection_acquire_ms"] = round(
            (perf_counter() - connection_started) * 1000,
            2,
        )

    try:
        adapter_started = perf_counter()
        _register_vector_type(connection.connection)
        if timings is not None:
            timings["vector_adapter_ms"] = round(
                (perf_counter() - adapter_started) * 1000,
                2,
            )

        with connection.cursor() as cursor:
            query_started = perf_counter()
            cursor.execute(
                query,
                (*query_vectors, limit),
            )
            rows = cursor.fetchall()
            if timings is not None:
                timings["vector_query_ms"] = round(
                    (perf_counter() - query_started) * 1000,
                    2,
                )
                timings["input_frames"] = len(query_vectors)

        connection.commit()
        results = [[] for _ in query_vectors]
        for row in rows:
            results[row[0]].append({
                "mudra_id": row[1],
                "mudra_name": row[2],
                "mudra_slug": row[3],
                "similarity_score": cosine_distance_to_similarity(row[4]),
            })
        return results

    finally:
        release_started = perf_counter()
        connection.close()
        if timings is not None:
            timings["connection_release_ms"] = round(
                (perf_counter() - release_started) * 1000,
                2,
            )


def get_reference_vectors(mudra_name):
    """
    Retrieve all training reference vectors for a specific mudra.

    Args:
        mudra_name: Canonical mudra name.

    Returns:
        List of NumPy arrays, each containing 63 values.
    """

    if not isinstance(mudra_name, str) or not mudra_name.strip():
        raise ValueError("A valid mudra name is required.")

    connection = get_connection()

    try:
        _register_vector_type(connection.connection)

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT rs.embedding
                FROM public.reference_samples AS rs
                JOIN public.mudras AS m
                    ON m.id = rs.mudra_id
                WHERE m.name = %s
                  AND rs.split = 'train'
                ORDER BY rs.id;
                """,
                (mudra_name.strip(),)
            )

            rows = cursor.fetchall()

        connection.commit()

        vectors = []

        for row in rows:
            embedding = row[0]

            # Convert pgvector Vector into a NumPy array.
            vector_array = embedding.to_numpy()

            vector_array = np.asarray(
                vector_array,
                dtype=np.float64
            )

            if vector_array.shape != (63,):
                raise ValueError(
                    "A reference embedding does not contain 63 values."
                )

            if not np.isfinite(vector_array).all():
                raise ValueError(
                    "A reference embedding contains invalid values."
                )

            vectors.append(vector_array)

        return vectors

    finally:
        connection.close()
