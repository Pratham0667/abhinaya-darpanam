from app.database.db_connection import get_connection
from getpass import getpass

user_id = input("Enter your Supabase user ID: ").strip()

conn = get_connection()

try:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id FROM profiles WHERE id = %s;",
            (user_id,)
        )

        profile = cur.fetchone()

        if profile:
            print("\nPROFILE EXISTS")
        else:
            print("\nPROFILE NOT FOUND")

finally:
    conn.close()
