
from app.database.db_connection import get_connection


MUDRA_HAND_REQUIREMENTS = {
    "alapadmam": 1,
    "aralam": 1,
    "ardhachandran": 1,
    "ardhapathaka": 1,
    "bramaram": 1,
    "chandrakala": 1,
    "chaturam": 1,
    "hamsapaksha": 1,
    "hamsasyam": 1,
    "kangulam": 1,
    "kapith": 1,
    "katakamukha": 1,
    "katrimukha": 1,
    "mayura": 1,
    "mrigasirsha": 1,
    "mukulam": 1,
    "mushti": 1,
    "padmakosha": 1,
    "pathaka": 1,
    "samdamsha": 1,
    "sarpasirsha": 1,
    "shukatundam": 1,
    "sikharam": 1,
    "simhamukham": 1,
    "suchi": 1,
    "tamarachudam": 1,
    "tripathaka": 1,
    "trishulam": 1,
}


def _mudra_to_dict(columns, row):
    mudra = dict(zip(columns, row))
    mudra["hands_required"] = MUDRA_HAND_REQUIREMENTS[mudra["slug"]]
    return mudra


def get_all_mudras():
    """Fetch all mudras from the database."""
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, name, slug, description,
                       reference_image_path, instructions, created_at
                FROM public.mudras
                ORDER BY id;
                """
            )

            columns = [column[0] for column in cursor.description]
            rows = cursor.fetchall()

            return [_mudra_to_dict(columns, row) for row in rows]

    finally:
        connection.close()


def get_mudra_by_id(mudra_id):
    """Fetch one mudra using its database ID."""
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, name, slug, description,
                       reference_image_path, instructions, created_at
                FROM public.mudras
                WHERE id = %s;
                """,
                (mudra_id,)
            )

            row = cursor.fetchone()

            if row is None:
                return None

            columns = [column[0] for column in cursor.description]

            return _mudra_to_dict(columns, row)

    finally:
        connection.close()
