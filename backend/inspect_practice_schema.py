from app.database.db_connection import get_connection

conn = get_connection()

try:
    with conn.cursor() as cur:
        for table in ["practice_sessions", "recognition_results", "mudras"]:
            print(f"\n{'=' * 55}")
            print(f"TABLE: {table}")
            print("=" * 55)

            cur.execute("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = %s
                ORDER BY ordinal_position;
            """, (table,))

            for row in cur.fetchall():
                print(row)

            cur.execute("""
                SELECT conname, pg_get_constraintdef(oid)
                FROM pg_constraint
                WHERE conrelid = %s::regclass;
            """, (f"public.{table}",))

            print("\nConstraints:")
            for row in cur.fetchall():
                print(row)

finally:
    conn.close()
