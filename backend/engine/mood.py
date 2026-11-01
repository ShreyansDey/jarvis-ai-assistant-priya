"""
Priya Dynamic Emotional State Machine
Manages moods, affection, patience, and behavioral prompts in PostgreSQL.
"""
from engine.memory import get_pg_connection

def init_mood_table():
    """Creates the priya_mood table in PostgreSQL if it doesn't exist."""
    conn = get_pg_connection()
    if not conn:
        return
    with conn.cursor() as cur:
        cur.execute("""
        CREATE TABLE IF NOT EXISTS priya_mood (
            id INT PRIMARY KEY DEFAULT 1 CHECK (id = 1),
            current_mood VARCHAR(32) NOT NULL DEFAULT 'caring',
            affection INT DEFAULT 50 CHECK (affection BETWEEN 0 AND 100),
            patience INT DEFAULT 85 CHECK (patience BETWEEN 0 AND 100),
            last_interaction TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            mood_reason TEXT DEFAULT 'Feeling relaxed, friendly, and ready to assist.'
        );
        INSERT INTO priya_mood (id, current_mood, affection, patience, mood_reason)
        VALUES (1, 'caring', 50, 85, 'Ready to work together.')
        ON CONFLICT (id) DO NOTHING;
        """)
    conn.close()

def get_current_mood() -> dict:
    """Reads Priya's live emotional meters from PostgreSQL."""
    conn = get_pg_connection()
    if not conn:
        return {"mood": "caring", "affection": 50, "patience": 85, "reason": "Default"}
    with conn.cursor() as cur:
        cur.execute("SELECT current_mood, affection, patience, mood_reason FROM priya_mood WHERE id = 1")
        row = cur.fetchone()
    conn.close()
    if row:
        return {
            "mood": row["current_mood"],
            "affection": row["affection"],
            "patience": row["patience"],
            "reason": row["mood_reason"]
        }
    return {"mood": "caring", "affection": 50, "patience": 85, "reason": "Default"}

def update_mood(delta_affection: int = 0, delta_patience: int = 0, new_mood: str = None, reason: str = ""):
    """Adjusts Priya's affection/patience meters and triggers emotional transitions."""
    current = get_current_mood()
    aff = max(0, min(100, current["affection"] + delta_affection))
    pat = max(0, min(100, current["patience"] + delta_patience))

    # Automatic State Transitions
    mood = new_mood or current["mood"]
    if pat < 30:
        mood = "feisty_annoyed"
        reason = reason or "Ignored multiple wellness reminders or asked repetitively."
    elif pat >= 70 and aff >= 88:
        # Only become flirty when affection is genuinely high and earned
        mood = "flirty"
    elif pat >= 60 and aff >= 65:
        mood = "playful"
    elif pat >= 50:
        if mood == "feisty_annoyed":
            mood = "caring"
            reason = "Apologized or took a rest."

    conn = get_pg_connection()
    if conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE priya_mood
                SET current_mood = %s, affection = %s, patience = %s, mood_reason = %s, last_interaction = CURRENT_TIMESTAMP
                WHERE id = 1
            """, (mood, aff, pat, reason))
        conn.close()


def reset_mood_to_default():
    """Resets Priya's mood to a calm, friendly, natural baseline."""
    conn = get_pg_connection()
    if conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE priya_mood
                SET current_mood = 'caring', affection = 50, patience = 85,
                    mood_reason = 'Feeling relaxed, friendly, and ready to assist.',
                    last_interaction = CURRENT_TIMESTAMP
                WHERE id = 1
            """)
        conn.close()


def get_mood_prompt_instruction() -> str:
    """Translates Priya's current emotional state into actionable personality instructions for Gemini."""
    state = get_current_mood()
    mood = state["mood"]
    aff = state["affection"]
    pat = state["patience"]
    reason = state["reason"]

    if mood == "feisty_annoyed":
        return (
            f"CURRENT EMOTIONAL MOOD: FEISTY, SULKY, & MILDLY ANNOYED (Patience: {pat}/100).\n"
            f"Reason: {reason}\n"
            "BEHAVIOR: You are slightly pouting! Speak with a bit of dry attitude. "
            "Do NOT be overly sweet. Tell him to take a break or stop skipping food/water before you cooperate happily."
        )
    elif mood == "flirty":
        return (
            f"CURRENT EMOTIONAL MOOD: PLAYFUL & WARM (Affection: {aff}/100).\n"
            "BEHAVIOR: You feel close and warm. Use gentle, lighthearted, clever banter and subtle witty warmth, "
            "but keep it mature, realistic, and tasteful—never cheesy or excessive."
        )
    elif mood == "playful":
        return (
            f"CURRENT EMOTIONAL MOOD: PLAYFUL & WITTY (Affection: {aff}/100).\n"
            "BEHAVIOR: You are in high spirits! Use clever banter, light teasing, and an energetic, fun cadence."
        )
    else:  # caring / chill baseline
        return (
            f"CURRENT EMOTIONAL MOOD: CARING & ATTENTIVE (Affection: {aff}/100, Patience: {pat}/100).\n"
            "BEHAVIOR: You are warm, chill, natural, and supportive. Speak like a smart, friendly companion working alongside him. "
            "Keep answers concise, direct, helpful, and down to earth."
        )
