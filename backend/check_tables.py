from app.database.db_connection import get_connection

conn = get_connection()
cur = conn.cursor()

cur.execute("""
    SELECT table_name
    FROM information_schema.tables
    WHERE table_schema = 'public'
    AND table_type = 'BASE TABLE'
    ORDER BY table_name
""")

print("PROJECT DATABASE TABLES:")

for row in cur.fetchall():
    print(row[0])

cur.close()
conn.close()