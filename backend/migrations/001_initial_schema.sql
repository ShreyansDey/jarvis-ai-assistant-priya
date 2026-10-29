-- ==============================================================================
-- Migration: 001_initial_schema.sql
-- Description: Core tables for conversations, messages, and episodic memory
-- ==============================================================================

-- 1. Conversations tracking
CREATE TABLE IF NOT EXISTS conversations (
    id VARCHAR(64) PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP NULL,
    total_turns INT DEFAULT 0,
    mood_summary TEXT NULL
);

-- 2. Individual dialogue messages
CREATE TABLE IF NOT EXISTS messages (
    id VARCHAR(64) PRIMARY KEY,
    conversation_id VARCHAR(64) NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    sender VARCHAR(32) NOT NULL CHECK(sender IN ('user', 'priya', 'system', 'proactive')),
    content TEXT NOT NULL,
    sentiment_score REAL DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id);

-- 3. Episodic Semantic Memory (Long-term persistent user & project knowledge)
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

CREATE INDEX IF NOT EXISTS idx_memory_subject ON episodic_memories(subject);
CREATE INDEX IF NOT EXISTS idx_memory_category ON episodic_memories(category);

