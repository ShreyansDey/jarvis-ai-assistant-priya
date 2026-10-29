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


def set_state_callback(callback):
    """Registers state listener for UI synchronization: fn(mode: str, caption: str, metadata: dict)."""
    global _state_callback
    _state_callback = callback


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

    r = sr.Recognizer()
    r.dynamic_energy_threshold = True
    try:
        with get_microphone() as source:
            r.adjust_for_ambient_noise(source, duration=0.8)
    except Exception:
        pass

    is_awake = False

    while True:
        # Strict Half-Duplex: Pause listening while Priya is speaking so her own voice doesn't loop back
        if is_speaking():
            time.sleep(0.2)
            continue

        with get_microphone() as source:
            if not is_awake:
                print("\nListening for wake word.....", flush=True)
                _notify("idle", "Standing by. Say 'Hey Priya' to speak.")
                r.pause_threshold = 1.0
                try:
                    audio = r.listen(source)  # Waits indefinitely for wake word
                except Exception:
                    continue
            else:
                print("\nListening for your command (follow-up mode).....", flush=True)
                _notify("listening", "Listening to your voice...")
                # Allow a natural 1.3s speech pause so Priya doesn't interrupt mid-sentence
                r.pause_threshold = 1.3
                try:
                    # Give 8 seconds of silence for follow-up before returning to standby
                    audio = r.listen(source, timeout=8, phrase_time_limit=15)
                except sr.WaitTimeoutError:
                    print("\n[Follow-up timeout] Returning to standby.", flush=True)
                    is_awake = False
                    _notify("idle", "Standing by. Say 'Hey Priya' to speak.")
                    continue
                except Exception:
                    is_awake = False
                    _notify("idle", "Standing by. Say 'Hey Priya' to speak.")
                    continue

            try:
                _notify("thinking", "Processing speech...")
                text = r.recognize_google(audio).lower()
                print(f"Heard: {text}", flush=True)
                _notify("thinking", f'Heard: "{text}"', {"heard": text})

                # 1. Standby / Sleep commands from user
                if any(w in text for w in ["that's all", "thank you", "thanks", "go to sleep", "sleep", "standby", "dismiss"]):
                    speak("Going on standby. Call me if you need me!")
                    is_awake = False
                    continue

                # 2. Complete shutdown commands
                if any(w in text for w in ["stop", "exit", "quit", "shut down", "shutdown", "bye"]):
                    speak("Goodbye! Going offline.")
                    sys.exit(0)

                # 3. Standby Mode: Waiting for wake word
                if not is_awake:
                    matched_wake = None
                    for w in sorted(WAKE_WORDS, key=len, reverse=True):
                        if w in text:
                            matched_wake = w
                            break

                    if matched_wake:
                        is_awake = True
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
