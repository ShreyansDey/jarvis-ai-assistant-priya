"""
Priya Database Migration Runner
Applies versioned SQL migrations to PostgreSQL (priya_db).
"""
import os
import sys

# Ensure UTF-8 output encoding on Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure backend root is in sys.path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from engine.memory import get_pg_connection

def run_migrations():
    """Runs all pending SQL migration files in sequence."""
    print("[PostgreSQL]: Checking database migrations...")
    conn = get_pg_connection()
    if not conn:
        print("[Error]: Could not connect to PostgreSQL. Check your .env configuration.")
        return False

    migrations_dir = os.path.dirname(os.path.abspath(__file__))

    with conn.cursor() as cur:
        # 1. Ensure migrations tracking table exists
        cur.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version VARCHAR(255) PRIMARY KEY,
            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # 2. Get list of already applied migrations
        cur.execute("SELECT version FROM schema_migrations")
        applied = {row["version"] for row in cur.fetchall()}

        # 3. Find and sort all .sql migration files
        sql_files = sorted([f for f in os.listdir(migrations_dir) if f.endswith(".sql")])

        applied_count = 0
        for sql_file in sql_files:
            if sql_file not in applied:
                print(f"[Applying]: {sql_file}...")
                file_path = os.path.join(migrations_dir, sql_file)
                with open(file_path, "r", encoding="utf-8") as f:
                    sql_content = f.read()

                # Execute migration statements
                cur.execute(sql_content)
                cur.execute("INSERT INTO schema_migrations (version) VALUES (%s)", (sql_file,))
                applied_count += 1
                print(f"[Success]: Applied {sql_file}")
            else:
                print(f"[Cached]: Already applied {sql_file}")

    conn.close()
    if applied_count == 0:
        print("[Status]: Database schema is completely up to date!")
    else:
        print(f"[Status]: Successfully applied {applied_count} new migration(s)!")
    return True

if __name__ == "__main__":
    run_migrations()
