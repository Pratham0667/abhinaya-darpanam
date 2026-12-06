from app.database.db_connection import get_connection

conn = get_connection()

try:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, name
            FROM mudras
            ORDER BY id
            LIMIT 10;
        """)

        print("Available mudras:")
        for row in cur.fetchall():
            print(row)

finally:
    conn.close()
