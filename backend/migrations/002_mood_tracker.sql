-- ==============================================================================
-- Migration: 002_mood_tracker.sql
-- Description: Dynamic emotional state machine and affection/patience meters
-- Dialect: PostgreSQL
-- ==============================================================================

CREATE TABLE IF NOT EXISTS priya_mood (
    id INT PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    current_mood VARCHAR(32) NOT NULL DEFAULT 'caring',
    affection INT DEFAULT 50 CHECK (affection BETWEEN 0 AND 100),
    patience INT DEFAULT 85 CHECK (patience BETWEEN 0 AND 100),
    last_interaction TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    mood_reason TEXT DEFAULT 'Feeling relaxed, friendly, and ready to assist.'
);

-- Seed initial default mood row if not exists
INSERT INTO priya_mood (id, current_mood, affection, patience, mood_reason)
VALUES (1, 'caring', 50, 85, 'Ready to work together.')
ON CONFLICT (id) DO NOTHING;


