# 05. Memory Architecture & Database Schema

---

## 1. Multi-Tiered Memory Hierarchy

To simulate human-level intelligence, Neumotron utilizes a **four-tiered memory architecture**:

```text
+-------------------------------------------------------------------------------+
|  TIER 1: WORKING CONTEXT MEMORY (In-Memory RAM)                                |
|  * Last 10-15 conversation turns in current session                           |
|  * Active tool outputs, currently open window context                         |
+---------------------------------------^---------------------------------------+
                                        |
+---------------------------------------v---------------------------------------+
|  TIER 2: EPISODIC & AUDIT STORAGE (SQLite / PostgreSQL)                       |
|  * Structured conversation transcripts with timestamps                        |
|  * Detailed tool execution history and hardware telemetry snapshots           |
+---------------------------------------^---------------------------------------+
                                        |
+---------------------------------------v---------------------------------------+
|  TIER 3: SEMANTIC KNOWLEDGE & FACT GRAPH (Relational + Entity Table)           |
|  * Structured facts about Shreyans (preferences, tech stack, routines, goals) |
|  * Updated autonomously by background reflection loops                        |
+---------------------------------------^---------------------------------------+
                                        |
+---------------------------------------v---------------------------------------+
|  TIER 4: VECTOR EMBEDDING STORE (sqlite-vec / ChromaDB)                       |
|  * 768-dim / 1536-dim vector embeddings of past conversations & documents     |
|  * Semantic similarity search for context injection ("What did we fix yesterday?")|
+-------------------------------------------------------------------------------+
```

---

## 2. Complete Relational Database Schema (DDL)

The schema is written in standard ANSI SQL, optimized for **SQLite (with WAL mode)** and 100% portable to **PostgreSQL**.

```sql
-- Enable Write-Ahead Logging for high-concurrency read/writes
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ============================================================================
-- 1. CONVERSATIONS & SESSIONS
-- ============================================================================
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,                       -- UUID v4
    title TEXT NOT NULL,                       -- Auto-generated summary title
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP NULL,
    total_turns INTEGER DEFAULT 0,
    mood_summary TEXT NULL                     -- Emotional summary of the session
);

-- ============================================================================
-- 2. MESSAGES & TRANSCRIPTS
-- ============================================================================
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,                       -- UUID v4
    conversation_id TEXT NOT NULL,
    sender TEXT NOT NULL CHECK(sender IN ('user', 'neumotron', 'system', 'proactive')),
    content TEXT NOT NULL,
    tokens_used INTEGER DEFAULT 0,
    sentiment_score REAL DEFAULT 0.0,          -- Range: -1.0 (frustrated) to +1.0 (happy)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_messages_time ON messages(created_at);

-- ============================================================================
-- 3. EPISODIC SEMANTIC MEMORY (Facts about the User & World)
-- ============================================================================
CREATE TABLE IF NOT EXISTS episodic_memories (
    id TEXT PRIMARY KEY,                       -- UUID v4
    category TEXT NOT NULL CHECK(category IN ('preference', 'fact', 'habit', 'project', 'emotion', 'person')),
    subject TEXT NOT NULL,                     -- e.g., "Shreyans"
    predicate TEXT NOT NULL,                   -- e.g., "prefers_theme", "works_on_project"
    object TEXT NOT NULL,                      -- e.g., "Dark Neon Glassmorphism", "Neumotron"
    confidence REAL DEFAULT 1.0,               -- 0.0 to 1.0 certainty score
    times_recalled INTEGER DEFAULT 0,
    last_recalled_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_memory_category ON episodic_memories(category);
CREATE INDEX IF NOT EXISTS idx_memory_subject ON episodic_memories(subject);

-- ============================================================================
-- 4. PROACTIVE TRIGGERS & REMINDERS
-- ============================================================================
CREATE TABLE IF NOT EXISTS proactive_triggers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    trigger_type TEXT NOT NULL CHECK(trigger_type IN ('time_schedule', 'system_event', 'idle_interval', 'recurring')),
    condition_expression TEXT NOT NULL,        -- JSON or cron expression (e.g., "0 9 * * *", "battery < 15")
    cooldown_seconds INTEGER DEFAULT 3600,     -- Prevent spamming
    last_fired_at TIMESTAMP NULL,
    is_active INTEGER DEFAULT 1,               -- 1 = True, 0 = False
    message_prompt TEXT NOT NULL,              -- Prompt passed to LLM when fired
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- 5. ACTION & TOOL AUDIT TRAIL
-- ============================================================================
CREATE TABLE IF NOT EXISTS action_audit_log (
    id TEXT PRIMARY KEY,
    tool_name TEXT NOT NULL,
    arguments_json TEXT NOT NULL,
    execution_status TEXT NOT NULL CHECK(execution_status IN ('SUCCESS', 'FAILED', 'REJECTED_BY_USER', 'PENDING')),
    result_json TEXT NULL,
    execution_duration_ms INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_audit_tool ON action_audit_log(tool_name);
CREATE INDEX IF NOT EXISTS idx_audit_time ON action_audit_log(created_at);

-- ============================================================================
-- 6. DEVICE REGISTRY (PC & Mobile Connections)
-- ============================================================================
CREATE TABLE IF NOT EXISTS device_registry (
    id TEXT PRIMARY KEY,
    device_name TEXT NOT NULL,                 -- e.g., "Shreyans-PC", "Shreyans-Galaxy-S24"
    device_type TEXT NOT NULL CHECK(device_type IN ('host_desktop', 'mobile_android', 'mobile_ios', 'web_client')),
    auth_token_hash TEXT NOT NULL,
    last_ip_address TEXT NULL,
    last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_trusted INTEGER DEFAULT 1
);
```

---

## 3. Autonomous Reflection & Fact Extraction Pipeline

Neumotron continuously consolidates memory in the background without slowing down real-time vocal replies:

```text
User says: "I usually prefer drinking black coffee when coding late at night."
                                │
                                ▼
         [ Real-time Fast Path: Responds vocally within 600ms ]
                                │
                                ▼ (Background Async Task)
     [ LLM Reflection Worker: Inspects turn for persistent knowledge ]
                                │
                                ▼
      Extracted JSON:
      {
        "category": "preference",
        "subject": "Shreyans",
        "predicate": "drinks",
        "object": "black coffee during late-night coding",
        "confidence": 0.95
      }
                                │
                                ▼
       INSERT OR REPLACE INTO episodic_memories (...)
```

When Shreyans later remarks: *"I'm feeling sleepy, get my focus routine started,"* Neumotron can retrieve this memory and say:

> *"I've got your IDE and music ready. Want me to remind you to brew that black coffee?"*
