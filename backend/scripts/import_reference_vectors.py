
import csv
import math
from pathlib import Path

from pgvector.psycopg2 import register_vector

from app.database.db_connection import get_connection


BASE_DIR = Path(__file__).resolve().parents[1]
SPLITS = ["train", "validation", "test"]
BATCH_SIZE = 250


def load_mudra_mapping(cursor):
    cursor.execute("SELECT id, name FROM public.mudras")
    return {name: mudra_id for mudra_id, name in cursor.fetchall()}


def validate_embedding(row, feature_columns):
    values = [float(row[column]) for column in feature_columns]

    if len(values) != 63:
        raise ValueError("Embedding must contain exactly 63 values.")

    if not all(math.isfinite(value) for value in values):
        raise ValueError("Embedding contains invalid numerical values.")

    return values


def main():
    connection = get_connection()

    try:
        register_vector(connection)

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT format_type(a.atttypid, a.atttypmod)
                FROM pg_attribute a
                WHERE a.attrelid = 'public.reference_samples'::regclass
                  AND a.attname = 'embedding'
                  AND NOT a.attisdropped;
            """)

            embedding_type = cursor.fetchone()[0]

            if embedding_type != "vector(63)":
                raise RuntimeError(
                    f"Expected vector(63), found {embedding_type}"
                )

            mudra_mapping = load_mudra_mapping(cursor)

            cursor.execute(
                "SELECT COUNT(*) FROM public.reference_samples"
            )
            existing_count = cursor.fetchone()[0]

            if existing_count != 0:
                raise RuntimeError(
                    f"Reference table is not empty: {existing_count} rows."
                )

            total_inserted = 0

            for split_name in SPLITS:
                csv_path = (
                    BASE_DIR / "dataset" / "splits"
                    / f"{split_name}.csv"
                )

                if not csv_path.exists():
                    raise FileNotFoundError(csv_path)

                print(f"\nProcessing {split_name}...")

                batch = []

                with csv_path.open(
                    "r", newline="", encoding="utf-8-sig"
                ) as file:
                    reader = csv.DictReader(file)

                    feature_columns = [
                        f"feature_{i}" for i in range(63)
                    ]

                    required_columns = {
                        "mudra", "source_folder", "filename",
                        *feature_columns
                    }

                    if not required_columns.issubset(
                        reader.fieldnames or []
                    ):
                        raise ValueError(
                            f"Unexpected CSV columns in {csv_path}"
                        )

                    for row in reader:
                        mudra_name = row["mudra"]

                        if mudra_name not in mudra_mapping:
                            raise ValueError(
                                f"Unknown mudra: {mudra_name}"
                            )

                        embedding = validate_embedding(
                            row, feature_columns
                        )

                        batch.append((
                            mudra_mapping[mudra_name],
                            embedding,
                            row["source_folder"],
                            row["filename"],
                            split_name
                        ))

                        if len(batch) >= BATCH_SIZE:
                            insert_batch(cursor, batch)
                            total_inserted += len(batch)
                            batch.clear()

                    if batch:
                        insert_batch(cursor, batch)
                        total_inserted += len(batch)

                print(f"{split_name} processed successfully.")

            cursor.execute("""
                SELECT split, COUNT(*)
                FROM public.reference_samples
                GROUP BY split
                ORDER BY split;
            """)

            print("\nDATABASE IMPORT SUMMARY:")

            for split_name, count in cursor.fetchall():
                print(f"{split_name}: {count}")

            print("Total inserted:", total_inserted)

        connection.commit()
        print("\nREFERENCE VECTOR IMPORT SUCCESSFUL.")

    except Exception:
        connection.rollback()
        print("\nImport failed. All changes rolled back.")
        raise

    finally:
        connection.close()


def insert_batch(cursor, batch):
    from psycopg2.extras import execute_values

    execute_values(
        cursor,
        """
        INSERT INTO public.reference_samples
        (mudra_id, embedding, source_folder, filename, split)
        VALUES %s
        """,
        batch,
        template="(%s, %s, %s, %s, %s)",
        page_size=BATCH_SIZE
    )


if __name__ == "__main__":
    main()
