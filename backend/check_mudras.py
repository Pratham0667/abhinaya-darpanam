from app.database.db_connection import get_connection

conn = get_connection()
cur = conn.cursor()

cur.execute("""
    SELECT id, name, slug
    FROM public.mudras
    ORDER BY name;
""")

print("SUPABASE MUDRA RECORDS:")

for row in cur.fetchall():
    print(row)

cur.close()
conn.close()