from app.database.db_connection import get_connection

conn = get_connection()
cur = conn.cursor()

cur.execute("""
    SELECT COUNT(*)
    FROM public.reference_samples;
""")

print("Existing reference vectors:", cur.fetchone()[0])

cur.close()
conn.close()