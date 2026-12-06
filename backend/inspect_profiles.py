from app.database.db_connection import get_connection

conn = get_connection()

try:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = 'profiles'
            ORDER BY ordinal_position;
        """)

        print("PROFILES TABLE:")
        for row in cur.fetchall():
            print(row)

        cur.execute("""
            SELECT conname, pg_get_constraintdef(oid)
            FROM pg_constraint
            WHERE conrelid = 'public.profiles'::regclass;
        """)

        print("\nCONSTRAINTS:")
        for row in cur.fetchall():
            print(row)

finally:
    conn.close()
