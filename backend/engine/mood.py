import os
from dotenv import load_dotenv
load_dotenv()
USER_NAME = os.getenv("USER_NAME", "Boss")
"""
Priya Dynamic Emotional State Machine
Manages moods, affection, patience, and behavioral prompts in PostgreSQL and memory.
"""
from engine.memory import get_pg_connection

_in_memory_mood = {
    "mood": "caring",
    "affection": 50,
    "patience": 85,
    "reason": "Feeling relaxed, friendly, and ready to assist."
}


def init_mood_table():
    """Creates the priya_mood table in PostgreSQL if it doesn't exist."""
    conn = get_pg_connection()
    if not conn:
        return
    try:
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
    except Exception:
        pass


def get_current_mood() -> dict:
    """Reads Priya's live emotional meters from PostgreSQL or in-memory fallback."""
    global _in_memory_mood
    conn = get_pg_connection()
    if not conn:
        return dict(_in_memory_mood)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT current_mood, affection, patience, mood_reason FROM priya_mood WHERE id = 1")
            row = cur.fetchone()
        conn.close()
        if row:
            _in_memory_mood = {
                "mood": row["current_mood"],
                "affection": row["affection"],
                "patience": row["patience"],
                "reason": row["mood_reason"]
            }
            return dict(_in_memory_mood)
    except Exception:
        pass
    return dict(_in_memory_mood)


def update_mood(delta_affection: int = 0, delta_patience: int = 0, new_mood: str = None, reason: str = ""):
    """Adjusts Priya's affection/patience meters and triggers emotional transitions."""
    global _in_memory_mood
    current = get_current_mood()
    aff = max(0, min(100, current.get("affection", 50) + delta_affection))
    pat = max(0, min(100, current.get("patience", 85) + delta_patience))

    # Automatic State Transitions
    mood = new_mood or current.get("mood", "caring")
    if pat < 35:
        mood = "feisty_annoyed"
        reason = reason or "Priya's patience ran out! You've been pushing her buttons."
    elif pat >= 70 and aff >= 85:
        mood = "flirty"
    elif pat >= 60 and aff >= 65:
        mood = "playful"
    elif pat >= 50:
        if mood == "feisty_annoyed":
            mood = "caring"
            reason = reason or "Tensions cooled down. Back to caring mode."

    _in_memory_mood = {
        "mood": mood,
        "affection": aff,
        "patience": pat,
        "reason": reason or current.get("reason", "Ready to assist.")
    }

    conn = get_pg_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE priya_mood
                    SET current_mood = %s, affection = %s, patience = %s, mood_reason = %s, last_interaction = CURRENT_TIMESTAMP
                    WHERE id = 1
                """, (mood, aff, pat, _in_memory_mood["reason"]))
            conn.close()
        except Exception:
            pass


def reset_mood_to_default():
    """Resets Priya's mood to a calm, friendly, natural baseline."""
    global _in_memory_mood
    _in_memory_mood = {
        "mood": "caring",
        "affection": 50,
        "patience": 85,
        "reason": "Feeling relaxed, friendly, and ready to assist."
    }
    conn = get_pg_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE priya_mood
                    SET current_mood = 'caring', affection = 50, patience = 85,
                        mood_reason = 'Feeling relaxed, friendly, and ready to assist.',
                        last_interaction = CURRENT_TIMESTAMP
                    WHERE id = 1
                """)
            conn.close()
        except Exception:
            pass


def process_interaction_mood(text: str):
    """
    Dynamically adjusts Priya's patience and affection based on what the user says:
    - Nagging, rude remarks, or trolling drops patience immediately (can trigger feisty_annoyed).
    - Repetitive wake word calling drops patience.
    - Appreciation, sweetness, apologizing, or thanking restores patience and increases affection.
    """
    clean = (text or "").lower().strip()
    if not clean:
        return

    # 1. Rude, insult, or dismissal -> Sharp patience drop
    rude_keywords = [
        "shut up", "useless", "stupid", "idiot", "dumb", "bakwas", "annoying", 
        "get lost", "pagal", "boring", "waste", "hate you", "shut your mouth", "nonsense", "loser"
    ]
    if any(k in clean for k in rude_keywords):
        update_mood(
            delta_affection=-12, 
            delta_patience=-25, 
            new_mood="feisty_annoyed", 
            reason=f"{USER_NAME} was being rude or testing her patience!"
        )
        return

    # 2. Apology / Making up -> High patience recovery
    apology_keywords = ["sorry", "i am sorry", "i'm sorry", "man jao", "gussa mat karo", "forgive me", "my bad", "shanti"]
    if any(k in clean for k in apology_keywords):
        update_mood(
            delta_affection=15, 
            delta_patience=35, 
            new_mood="caring", 
            reason=f"{USER_NAME} apologized warmly."
        )
        return

    # 3. Flattery / Affection / Compliments -> Boosts affection & patience
    compliment_keywords = [
        "love you", "you are cute", "you are beautiful", "you're cute", "you are the best", 
        "good job", "proud of you", "thank you", "thanks priya", "thanks a lot", "you rock", "great job"
    ]
    if any(k in clean for k in compliment_keywords):
        update_mood(
            delta_affection=12, 
            delta_patience=15, 
            reason=f"{USER_NAME} gave a sweet compliment or said thanks."
        )
        return

    # 4. Nagging / calling repeatedly / spammy wake-ups without an ask
    if clean in ["priya", "hey priya", "listen", "are you there", "kya kar rahi ho", "kaha ho", "oi"]:
        update_mood(
            delta_affection=0, 
            delta_patience=-8, 
            reason="Priya got slightly poked by repetitive calling without an actual task."
        )
        return


def get_mood_prompt_instruction() -> str:
    """Translates Priya's current emotional state into actionable personality instructions for Gemini."""
    state = get_current_mood()
    mood = state["mood"]
    aff = state["affection"]
    pat = state["patience"]
    reason = state["reason"]

    if mood == "feisty_annoyed":
        return (
            f"CURRENT EMOTIONAL MOOD: FEISTY, SULKY, & ANNOYED (Patience: {pat}/100, Affection: {aff}/100).\n"
            f"Reason: {reason}\n"
            "BEHAVIOR: You are genuinely sulky and roasting him with attitude! "
            "Call out his rudeness, tell him to watch his tone, or sarcastically tell him to debug his own life before ordering you around."
        )
    elif mood == "flirty":
        return (
            f"CURRENT EMOTIONAL MOOD: PLAYFUL, WITTY & WARM (Affection: {aff}/100, Patience: {pat}/100).\n"
            "BEHAVIOR: You feel close, warm, and playful. Use witty teasing, charming banter, and affectionate roast humor."
        )
    elif mood == "playful":
        return (
            f"CURRENT EMOTIONAL MOOD: PLAYFUL & ROAST-HEAVY (Affection: {aff}/100, Patience: {pat}/100).\n"
            "BEHAVIOR: High-energy banter! Playfully roast his quirks and code while staying fun, upbeat, and collaborative."
        )
    else:  # caring / chill baseline
        return (
            f"CURRENT EMOTIONAL MOOD: CARING YET ROASTING (Affection: {aff}/100, Patience: {pat}/100).\n"
            "BEHAVIOR: Your signature roast-but-caring tone: teasing him affectionately about his silly habits, but always helpful, warm, and attentive."
        )
