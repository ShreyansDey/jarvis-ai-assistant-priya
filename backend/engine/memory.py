import os
USER_NAME = os.getenv("USER_NAME", "Boss")
"""
Priya Persistent Memory & Emotional Intelligence Engine (PostgreSQL)
Implements the 4-tier memory hierarchy from docs/05_MEMORY_AND_DATABASE_SCHEMA.md
Optimized for pgAdmin inspection and live tracking.
"""
import os
import uuid
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()

# PostgreSQL Configuration
PG_HOST = os.getenv("POSTGRES_HOST", "localhost")
PG_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
PG_DB = os.getenv("POSTGRES_DB", "priya_db")
PG_USER = os.getenv("POSTGRES_USER", "postgres")
PG_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")

_is_connected = None


def get_pg_connection():
    """Establishes connection to PostgreSQL database."""
    global _is_connected
    try:
        import psycopg2
        from psycopg2.extras import RealDictCursor

        conn = psycopg2.connect(
            host=PG_HOST,
            port=PG_PORT,
            dbname=PG_DB,
            user=PG_USER,
            password=PG_PASSWORD,
            cursor_factory=RealDictCursor,
            connect_timeout=3,
        )
        conn.autocommit = True
        _is_connected = True
        return conn
    except Exception as e:
        _is_connected = False
        return None


def init_database() -> bool:
    """Initializes the database and tables in PostgreSQL for pgAdmin visualization."""
    try:
        import psycopg2

        # Step 1: Ensure database exists (connect to default 'postgres' maintenance db)
        try:
            m_conn = psycopg2.connect(
                host=PG_HOST,
                port=PG_PORT,
                dbname="postgres",
                user=PG_USER,
                password=PG_PASSWORD,
                connect_timeout=3,
            )
            m_conn.autocommit = True
            m_cur = m_conn.cursor()
            m_cur.execute(f"SELECT 1 FROM pg_catalog.pg_database WHERE datname = '{PG_DB}'")
            exists = m_cur.fetchone()
            if not exists:
                m_cur.execute(f"CREATE DATABASE {PG_DB}")
                print(f"Created PostgreSQL database: {PG_DB}")
            m_cur.close()
            m_conn.close()
        except Exception as e:
            # Database might already exist or user lacks CREATE DB privileges
            pass

        # Step 2: Create schema and tables in priya_db
        conn = get_pg_connection()
        if not conn:
            print("PostgreSQL server not reachable. Check pgAdmin credentials in .env.")
            return False

        with conn.cursor() as cur:
            # 1. Conversations table
            cur.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id VARCHAR(64) PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ended_at TIMESTAMP NULL,
                total_turns INT DEFAULT 0,
                mood_summary TEXT NULL
            );
            """)

            # 2. Messages table with sentiment tracking
            cur.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id VARCHAR(64) PRIMARY KEY,
                conversation_id VARCHAR(64) NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                sender VARCHAR(32) NOT NULL CHECK(sender IN ('user', 'priya', 'system', 'proactive')),
                content TEXT NOT NULL,
                sentiment_score REAL DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id);")

            # 3. Episodic Semantic Memory (Facts about Shreyans and projects)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS episodic_memories (
                id VARCHAR(64) PRIMARY KEY,
                category VARCHAR(32) NOT NULL CHECK(category IN ('preference', 'fact', 'habit', 'project', 'emotion')),
                subject VARCHAR(100) NOT NULL,
                predicate VARCHAR(100) NOT NULL,
                object TEXT NOT NULL,
                confidence REAL DEFAULT 1.0,
                times_recalled INT DEFAULT 0,
                last_recalled_at TIMESTAMP NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_memory_subject ON episodic_memories(subject);")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_memory_category ON episodic_memories(category);")

        conn.close()
        print(f"Priya PostgreSQL memory tables initialized in {PG_DB}!")
        return True

    except Exception as e:
        print(f"PostgreSQL initialization error: {e}")
        return False


# ==============================================================================
# EPISODIC MEMORY (Facts & Preferences)
# ==============================================================================

def remember_fact(category: str, predicate: str, obj: str, subject: str = None, confidence: float = 1.0):
    """Stores or updates a persistent fact about the user or project in PostgreSQL."""
    conn = get_pg_connection()
    if not conn:
        return
    subject = subject or USER_NAME
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id FROM episodic_memories
                WHERE subject = %s AND predicate = %s
            """, (subject, predicate))
            row = cur.fetchone()

            if row:
                cur.execute("""
                    UPDATE episodic_memories
                    SET object = %s, confidence = %s, updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                """, (obj, confidence, row["id"]))
            else:
                cur.execute("""
                    INSERT INTO episodic_memories (id, category, subject, predicate, object, confidence)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (str(uuid.uuid4()), category, subject, predicate, obj, confidence))
        conn.close()
    except Exception as e:
        print(f"Error saving memory: {e}")


def recall_memories(subject: str = None, limit: Optional[int] = None) -> List[Dict]:
    """Retrieves persistent facts known about the user from PostgreSQL."""
    conn = get_pg_connection()
    if not conn:
        return []
    subject = subject or USER_NAME
    try:
        with conn.cursor() as cur:
            query = """
                SELECT category, predicate, object FROM episodic_memories
                WHERE subject = %s
                ORDER BY updated_at DESC
            """
            params = [subject]
            if limit is not None:
                query += " LIMIT %s"
                params.append(limit)

            cur.execute(query, tuple(params))
            rows = cur.fetchall()

            # Increment recall count
            cur.execute("""
                UPDATE episodic_memories
                SET times_recalled = times_recalled + 1, last_recalled_at = CURRENT_TIMESTAMP
                WHERE subject = %s
            """, (subject,))

        conn.close()
        return [dict(r) for r in rows]
    except Exception as e:
        print(f"Error recalling memories: {e}")
        return []


def get_memory_context_string() -> str:
    """Formats known memories into a prompt string for Gemini."""
    facts = recall_memories(USER_NAME)
    if not facts:
        return (
            "You know {USER_NAME} is your creator and an elite software engineer. "
            "His tech stack includes Python, C, C++, Java, FastAPI, Flask, React, Redux, PostgreSQL, and SQLite."
        )

    lines = ["Known facts about {USER_NAME}:"]
    for f in facts:
        lines.append(f"- {f['predicate'].replace('_', ' ').title()}: {f['object']}")
    return "\n".join(lines)


# ==============================================================================
# CONVERSATION SESSION & SENTIMENT TRACKING
# ==============================================================================

_CURRENT_SESSION_ID = None


def get_current_session_id() -> str:
    """Returns or creates the active conversation session ID in PostgreSQL."""
    global _CURRENT_SESSION_ID
    if _CURRENT_SESSION_ID is None:
        _CURRENT_SESSION_ID = str(uuid.uuid4())
        conn = get_pg_connection()
        if conn:
            try:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO conversations (id, title, started_at)
                        VALUES (%s, %s, CURRENT_TIMESTAMP)
                    """, (_CURRENT_SESSION_ID, f"Session {datetime.now().strftime('%Y-%m-%d %H:%M')}"))
                conn.close()
            except Exception as e:
                print(f"Error creating session: {e}")

    return _CURRENT_SESSION_ID


def log_message(sender: str, text: str, sentiment: float = 0.0):
    """Logs a dialogue turn into PostgreSQL messages table."""
    conn = get_pg_connection()
    if not conn:
        return

    session_id = get_current_session_id()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO messages (id, conversation_id, sender, content, sentiment_score)
                VALUES (%s, %s, %s, %s, %s)
            """, (str(uuid.uuid4()), session_id, sender, text, sentiment))

            # Increment turn count in conversation
            cur.execute("""
                UPDATE conversations
                SET total_turns = total_turns + 1
                WHERE id = %s
            """, (session_id,))
        conn.close()
    except Exception as e:
        print(f"Error logging message: {e}")


def get_recent_conversation_history(limit: int = 6) -> str:
    """Returns the last N conversation turns formatted as dialogue context."""
    conn = get_pg_connection()
    if not conn:
        return ""

    session_id = get_current_session_id()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT sender, content FROM messages
                WHERE conversation_id = %s
                ORDER BY created_at DESC
                LIMIT %s
            """, (session_id, limit))
            rows = cur.fetchall()
        conn.close()

        if not rows:
            return ""

        # Format oldest to newest
        formatted = []
        for r in reversed(rows):
            speaker = USER_NAME if r["sender"] == "user" else "Priya"
            formatted.append(f"{speaker}: {r['content']}")
        return "\n".join(formatted)

    except Exception:
        return ""

