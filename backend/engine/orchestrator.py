import sys
import re
import time
import random
import speech_recognition as sr
from engine.audio import speak, get_microphone, is_speaking
from engine.commands import process_command
from libraries.wakewords import WAKE_WORDS
from engine.project_architect import is_in_project_mode, is_in_interactive_program_mode

_state_callback = None
_is_engine_awake = False


def set_state_callback(callback):
    """Registers state listener for UI synchronization: fn(mode: str, caption: str, metadata: dict)."""
    global _state_callback
    _state_callback = callback


def set_engine_awake(awake: bool = True):
    """Shared state updater to wake or put Priya in standby across Web HUD and terminal."""
    global _is_engine_awake
    _is_engine_awake = awake
    if awake:
        _notify("listening", "Listening to your voice...")
    else:
        _notify("idle", "Standing by. Say 'Hey Priya' to speak.")


def is_engine_awake() -> bool:
    """Returns True if Priya is actively awake in follow-up listening mode."""
    global _is_engine_awake
    return _is_engine_awake


def _notify(mode: str, caption: str = "", metadata: dict = None):
    if _state_callback:
        try:
            _state_callback(mode, caption, metadata or {})
        except Exception:
            pass


def start_priya():
    """Main voice assistant listening and dispatch loop with continuous follow-up conversation."""
    _notify("speaking", "Initialising Priya...")
    speak("Initialising Priya...")
    _notify("idle", "Standing by. Say 'Hey Priya' to speak.")

    from engine.memory import init_database
    from engine.mood import init_mood_table, get_current_mood

    # 1. Initialize PostgreSQL memory & emotional state
    try:
        init_database()
        init_mood_table()
    except Exception as e:
        print(f"Database startup notice: {e}")

    # 2. Start Proactive Companion & Syntax Sentinel threads
    try:
        from engine.proactive_companion import start_proactive_companion
        start_proactive_companion()
    except Exception as e:
        print(f"Proactive companion startup notice: {e}")

    r = sr.Recognizer()
    r.dynamic_energy_threshold = True
    r.dynamic_energy_adjustment_damping = 0.15
    r.non_speaking_duration = 0.35
    try:
        with get_microphone() as source:
            r.adjust_for_ambient_noise(source, duration=0.8)
    except Exception:
        pass

    set_engine_awake(False)

    while True:
        # Strict Half-Duplex: Pause listening while Priya is speaking so her own voice doesn't loop back
        if is_speaking():
            time.sleep(0.2)
            continue

        with get_microphone() as source:
            if not _is_engine_awake:
                print("\nListening for wake word.....", flush=True)
                _notify("idle", "Standing by. Say 'Hey Priya' to speak.")
                # Crisp 0.65s pause threshold so short commands like 'pause', 'resume' trigger instantly
                r.pause_threshold = 0.65
                try:
                    audio = r.listen(source, phrase_time_limit=6)  # Prevents infinite music buffering
                except Exception:
                    continue
            else:
                print("\nListening for your command (follow-up mode).....", flush=True)
                _notify("listening", "Listening to your voice...")
                r.pause_threshold = 0.85
                try:
                    # Generous 14-second follow-up window so user has ample time to speak
                    audio = r.listen(source, timeout=14, phrase_time_limit=10)
                except sr.WaitTimeoutError:
                    print("\n[Follow-up timeout] Returning to standby.", flush=True)
                    set_engine_awake(False)
                    continue
                except Exception:
                    set_engine_awake(False)
                    continue

            try:
                _notify("thinking", "Processing speech...")
                text = r.recognize_google(audio).lower()
                print(f"Heard: {text}", flush=True)
                _notify("thinking", f'Heard: "{text}"', {"heard": text})

                # 1. Standby / Sleep commands from user
                if any(w in text for w in ["that's all", "thank you", "thanks", "go to sleep", "sleep", "standby", "dismiss"]):
                    speak("Going on standby. Call me if you need me!")
                    set_engine_awake(False)
                    continue

                # 2. High-Priority Bypass (Media & Active Code Errors work in Standby without wake word)
                if any(k in text for k in [
                    # Media bypass
                    "pause", "pause the song", "pause music", "pause video",
                    "resume", "resume the song", "resume music", "unpause",
                    "next song", "next track", "skip song", "skip track",
                    "previous song", "previous track", "last song",
                    "stop", "stop it", "stop that", "stop music", "stop the music",
                    "stop song", "stop the song", "stop playing", "stop video", "stop the video",
                    "mute", "unmute",
                    # Active code error & diagnostics bypass
                    "fix it", "fix the error", "fix this", "solve it", "solve the error", "auto fix",
                    "what is the issue", "what's the issue", "what issue", "what is wrong", "what's wrong",
                    "what happened", "what did i do wrong", "what mistake", "what was the error",
                    "what is the error", "what's the error", "explain the error", "explain the issue"
                ]):
                    process_command(text)
                    set_engine_awake(True)
                    continue

                # 3. Explicit Assistant Shutdown (Will not trigger on 'stop music')
                if any(w in text for w in ["exit assistant", "quit assistant", "shut down", "shutdown", "go offline", "goodbye priya", "turn off"]):
                    speak("Goodbye! Going offline.")
                    sys.exit(0)

                # 3. Standby Mode: Waiting for wake word
                if not _is_engine_awake:
                    matched_wake = None
                    for w in sorted(WAKE_WORDS, key=len, reverse=True):
                        if w in text:
                            matched_wake = w
                            break

                    if matched_wake:
                        set_engine_awake(True)
                        cmd = re.sub(rf"^.*?{re.escape(matched_wake)}\s*", "", text).strip()
                        if cmd and len(cmd) > 2:
                            # User spoke wake word + command in one breath
                            process_command(cmd)
                        else:
                            # Wake word only (e.g. "Hey Priya") -> greet and stay awake for follow-up
                            try:
                                mood_st = get_current_mood()["mood"]
                                if mood_st == "feisty_annoyed":
                                    options = [
                                        "What's up? Hope you're taking care of yourself today.",
                                        "I'm listening. Are you taking breaks?"
                                    ]
                                elif mood_st == "flirty":
                                    options = [
                                        "Hey there! What are we working on?",
                                        "I'm right here. What's on your mind?"
                                    ]
                                elif mood_st == "playful":
                                    options = [
                                        "Hey! Ready when you are. What's the plan?",
                                        "What fun thing are we building today?"
                                    ]
                                else:  # caring / chill baseline
                                    options = [
                                        "Hey! What are we working on?",
                                        "I'm listening, what's up?",
                                        "Right here. How can I help?"
                                    ]
                                speak(random.choice(options))
                            except Exception:
                                speak("I'm listening!")

                # 4. Active Mode: continuous back-and-forth conversation (stays awake)
                else:
                    process_command(text)
                    # Remains awake! You can speak your next follow-up immediately.

            except sr.UnknownValueError:
                # Did not catch words clearly; if awake, loop continues for another chance until timeout
                pass
            except sr.RequestError as e:
                print(f"Network error: {e}")
