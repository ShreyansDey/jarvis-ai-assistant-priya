import os
from dotenv import load_dotenv
load_dotenv()
USER_NAME = os.getenv("USER_NAME", "Boss")
USER_NICKNAME = os.getenv("USER_NICKNAME", "Boss")
"""
Priya & Priyansh Persona Manager.
Provides modular, dynamic switching between personas (Priya: female vs Priyansh: male)
with complete persona isolation across wake words, LLM system instructions, voice synthesis,
and Web HUD frontend templates.
"""

import os
import sys
import json
import random
from datetime import datetime
import threading
from typing import Dict, List, Optional, Callable

_persona_lock = threading.Lock()
_listeners: List[Callable[[Dict], None]] = []

def _get_personas_config_path() -> str:
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    return os.path.join(root, "voices", "personas.json")

def _load_personas_config() -> dict:
    path = _get_personas_config_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[PersonaManager]: Error loading personas.json: {e}")
    # Default fallback
    return {
        "active_persona": "priya",
        "personas": {
            "priya": {
                "id": "priya",
                "name": "Priya",
                "gender": "female",
                "wake_words": ["hey priya", "priya"],
                "voice_id": "en-IN-NeerjaNeural",
                "greeting": "Hey! Look who finally showed up. Ready to build something, or are we just staring at broken code?",
                "system_prompt": "You are Priya, {user_name}'s ({user_nickname}'s) personal female AI companion. Your core personality is a signature blend of roasting yet deeply caring: witty, sharp-tongued, sassy, and always ready to tease him about his coding bugs, sleep schedule, or procrastination—yet underneath, you are deeply protective, caring, affectionate, and loyal to him. You talk like someone close who roasts him because she genuinely cares. Never sound like a formal corporate AI or generic bot.",
                "ui_theme": "priya"
            },
            "priyansh": {
                "id": "priyansh",
                "name": "Priyansh",
                "gender": "male",
                "wake_words": ["hey priyansh", "priyansh"],
                "voice_id": "en-IN-PrabhatNeural",
                "greeting": "Priyansh in the house, Boss! Ready to lock in, or are we breaking another build today?",
                "system_prompt": "You are Priyansh, {user_name}'s ({user_nickname}'s) loyal guy best friend and AI wingman. You talk and act exactly like a college best friend who roasts him relentlessly for silly bugs, bad logic, or laziness ('Bro, did you really think that would compile?', 'Come on Boss, my GPU has more common sense than that!'), but you have his back 100% when it's time to grind and get things done. Confident, funny, brotherly, high-energy. Never sound like a formal corporate AI.",
                "ui_theme": "priyansh"
            }
        }
    }

def _save_personas_config(cfg: dict):
    path = _get_personas_config_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception as e:
        print(f"[PersonaManager]: Failed to save personas.json: {e}")

# In-memory cached config
_config = _load_personas_config()


def register_persona_change_listener(fn: Callable[[Dict], None]):
    """Registers a callback when persona changes, e.g. for WebSocket HUD broadcasting."""
    with _persona_lock:
        if fn not in _listeners:
            _listeners.append(fn)


def get_active_persona() -> dict:
    """Returns the full metadata dictionary of the currently active persona."""
    with _persona_lock:
        active_id = _config.get("active_persona", "priya")
        return _config.get("personas", {}).get(active_id, _config["personas"]["priya"])


def get_active_persona_name() -> str:
    """Returns 'Priya' or 'Priyansh'."""
    return get_active_persona().get("name", "Priya")


def get_active_persona_id() -> str:
    """Returns 'priya' or 'priyansh'."""
    return get_active_persona().get("id", "priya")


def get_active_wake_words() -> List[str]:
    """Returns wake words for the currently active persona only."""
    return get_active_persona().get("wake_words", ["hey priya", "priya"])


def get_active_voice() -> str:
    """Returns the neural voice ID for Edge-TTS or Kokoro matching the active persona."""
    return get_active_persona().get("voice_id", "en-IN-NeerjaNeural")


def get_active_system_prompt() -> str:
    """Returns the persona-specific system instruction string for Gemini and Groq."""
    return get_active_persona().get("system_prompt", "")


_last_greeting = ""

PRIYA_GREETINGS = {
    "morning": [
        "Good morning, {name}! Ready to write some clean code today, or are we brewing coffee first?",
        "Morning, {name}! Hope you slept well. What's our primary mission today?",
        "Good morning! Systems are online, breakfast is hopefully eaten, and Priya is ready.",
        "Morning {name}! Let's lock in and make today super productive."
    ],
    "afternoon": [
        "Good afternoon, {name}! How's the grind treating you today?",
        "Hey {name}, afternoon check-in! Did you remember to have lunch, or are you surviving on code alone?",
        "Good afternoon! Priya standing by. What are we tackling next?",
        "Hey there, {name}! Midday energy check. Ready when you are."
    ],
    "evening": [
        "Good evening, {name}! Winding down, or are we firing up an evening coding sprint?",
        "Evening, {name}! Great to see you. How was your day?",
        "Hey {name}, good evening! Systems are primed and ready for action.",
        "Evening {name}! Let's knock out these features and celebrate tonight."
    ],
    "night": [
        "Working late tonight, {name}? Don't forget your sleep schedule!",
        "Late night coding mode activated, {name}. I'm right here with you, but don't pull an all-nighter!",
        "Hey {name}! The world is asleep, but Priya is right here by your side. What are we fixing?",
        "Late hours, {name}! Stay hydrated, and don't stare at the screen without blinking."
    ],
    "witty": [
        "Hey! Look who finally showed up. Ready to build something, or are we just staring at broken code?",
        "Priya online and reporting for duty, {name}! What's on your mind?",
        "I was starting to think you forgot about me! What are we working on today, {name}?",
        "Ready when you are, {name}. Let's make some magic happen.",
        "Hey {name}! My neural weights are warmed up and ready. What are we diagnosing?"
    ]
}

PRIYANSH_GREETINGS = {
    "morning": [
        "Yo {name}, good morning! Time to wake up and conquer this code.",
        "Morning {name}! Hope your brain is defragmented and ready to grind.",
        "Rise and grind, {name}! Terminal is primed, let's ship some code today."
    ],
    "afternoon": [
        "Afternoon {name}! Hope the bugs aren't giving you too much trouble today.",
        "Yo {name}! Priyansh online. Let's knock out these afternoon tasks.",
        "Midday hustle, {name}! What build are we conquering right now?"
    ],
    "evening": [
        "Evening {name}! Ready for the second shift, or are we just vibing tonight?",
        "Yo {name}, good evening! Priyansh in the house. What's the play?",
        "Bro, you're back! Let's lock in for some evening development."
    ],
    "night": [
        "Night owl hours, {name}! Coffee in hand, let's crush this bug once and for all.",
        "Yo {name}, grinding past midnight? Classic! Let's make it count, then get some sleep.",
        "Late night squad assembled, {name}! What crazy feature are we building tonight?"
    ],
    "witty": [
        "Priyansh in the house, {name}! Ready to lock in, or are we breaking another build today?",
        "What's good, {name}! Bro code initialized. Point me at the target.",
        "The legend returns! Terminal is open, let's get down to business.",
        "Yo {name}! Zero compile errors today—deal? Let's get it."
    ]
}

def get_active_greeting(is_startup: bool = False) -> str:
    """
    Returns a dynamic, context-aware greeting based on:
    - Active persona (Priya vs Priyansh)
    - Time of day (morning, afternoon, evening, night)
    - User personalization ({user_nickname})
    - Anti-repetition (never repeats back-to-back)
    """
    global _last_greeting
    persona_id = get_active_persona_id()
    name = os.getenv("USER_NICKNAME") or os.getenv("USER_NAME") or "Boss"

    hour = datetime.now().hour
    if 5 <= hour < 12:
        period = "morning"
    elif 12 <= hour < 17:
        period = "afternoon"
    elif 17 <= hour < 21:
        period = "evening"
    else:
        period = "night"

    pool_dict = PRIYA_GREETINGS if persona_id == "priya" else PRIYANSH_GREETINGS

    # 70% time-of-day, 30% witty/playful
    if random.random() < 0.7:
        candidates = pool_dict.get(period, pool_dict["witty"])
    else:
        candidates = pool_dict["witty"]

    formatted = [c.format(name=name) for c in candidates]
    fresh = [f for f in formatted if f != _last_greeting]
    chosen = random.choice(fresh or formatted)
    _last_greeting = chosen
    return chosen


def is_priya_active() -> bool:
    return get_active_persona_id() == "priya"


def is_priyansh_active() -> bool:
    return get_active_persona_id() == "priyansh"


def switch_persona(target: str) -> str:
    """
    Switches the assistant persona between 'priya' and 'priyansh'.
    Updates runtime settings, wake words, prompts, and broadcasts HUD skin change.
    """
    global _config
    t = (target or "").strip().lower()
    with _persona_lock:
        current_id = _config.get("active_persona", "priya")

        # Check Priyansh / guy / boy first so "priyan" does not falsely match "priya"
        if any(w in t for w in ["priyansh", "priyan", "boy", "male", "brother", "guy", "ladka", "bro", "bhai", "dude"]):
            new_id = "priyansh"
        elif any(w in t for w in ["priya", "girl", "female", "sister", "woman", "ladki", "behen", "didi"]):
            new_id = "priya"
        else:
            return f"I can switch between Priya and Priyansh. Which one would you like, Boss?"

        if new_id == current_id:
            persona_name = _config["personas"][new_id]["name"]
            return f"I am already in {persona_name} mode, Boss!"

        _config["active_persona"] = new_id
        _save_personas_config(_config)
        persona_data = _config["personas"][new_id]

        # Synchronize all sys.modules aliases so every module in memory immediately sees the switch
        for mod_name in ("engine.persona_manager", "backend.engine.persona_manager"):
            mod = sys.modules.get(mod_name)
            if mod and hasattr(mod, "_config") and isinstance(mod._config, dict):
                mod._config["active_persona"] = new_id

    # Notify listeners (e.g. WebSocket server to broadcast to Web HUD)
    for listener in _listeners:
        try:
            listener(persona_data)
        except Exception:
            pass

    if new_id == "priyansh":
        return "Switching to Priyansh. Systems re-initialized. Ready to lock in and code, Boss!"
    else:
        return "Switching back to Priya! I'm right here with you, Boss. What are we working on next?"

