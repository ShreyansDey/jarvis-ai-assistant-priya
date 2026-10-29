import sys
import speech_recognition as sr
from engine.audio import speak, get_microphone
from engine.commands import process_command
from libraries.wakewords import WAKE_WORDS


def start_priya():
    """Main voice assistant listening and dispatch loop."""
    speak("Initialising Priya...")

    r = sr.Recognizer()
    r.energy_threshold = 200
    r.dynamic_energy_threshold = False

    is_awake = False

    while True:
        with get_microphone() as source:
            if not is_awake:
                print("\nListening for wake word.....")
            else:
                print("\nListening for your command.....")

            r.pause_threshold = 1
            audio = r.listen(source)

            try:
                text = r.recognize_google(audio).lower()
                print(f"Heard: {text}")

                # 1. Standby / Sleep mode: waiting for wake word
                if not is_awake:
                    # Allow instant shutdown from standby (e.g. "Priya stop", "Priya exit")
                    if any(w in text for w in ["stop", "exit", "quit", "shut down", "shutdown", "bye"]):
                        if any(w in text for w in WAKE_WORDS):
                            speak("Goodbye Shreyans! Going offline.")
                            sys.exit(0)

                    # Wake up on wake word
                    if any(word in text for word in WAKE_WORDS):
                        is_awake = True
                        speak("Yes Shreyans, I'm listening!")

                # 2. Active Mode: routes commands (projects, PC controls, weather, music, AI brain)
                else:
                    process_command(text)

            except sr.UnknownValueError:
                print("Audio too quiet or not recognized")
            except sr.RequestError as e:
                print(f"Network error: {e}")
