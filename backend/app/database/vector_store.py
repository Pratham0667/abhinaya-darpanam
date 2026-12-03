
import numpy as np
from pgvector.psycopg2 import register_vector

from app.database.db_connection import get_connection


def search_similar_vectors(vector, limit=3):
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

    connection = get_connection()

    try:
        register_vector(connection)

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    m.id AS mudra_id,
                    m.name AS mudra_name,
                    m.slug AS mudra_slug,
                    rs.filename,
                    rs.source_folder,
                    rs.split,
                    rs.embedding <=> %s AS cosine_distance
                FROM public.reference_samples AS rs
                JOIN public.mudras AS m
                    ON m.id = rs.mudra_id
                WHERE rs.split = 'train'
                ORDER BY rs.embedding <=> %s
                LIMIT %s;
                """,
                (query_vector, query_vector, limit)
            )

            rows = cursor.fetchall()

        results = []

        for row in rows:
            distance = float(row[6])
            similarity_score = 1.0 - (distance / 2.0)

            results.append({
                "mudra_id": row[0],
                "mudra_name": row[1],
                "mudra_slug": row[2],
                "filename": row[3],
                "source_folder": row[4],
                "split": row[5],
                "similarity_score": similarity_score
            })

        return results

    finally:
        connection.close()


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
        register_vector(connection)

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
