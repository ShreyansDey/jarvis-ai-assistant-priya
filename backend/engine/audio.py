import os
import uuid
import tempfile
import asyncio
import threading
import speech_recognition as sr
import edge_tts

# Suppress pygame banner
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame

# Natural human female voice:
PRIYA_VOICE = "en-IN-NeerjaNeural"

# Global lock to ensure thread-safe speech synthesis and playback
_speech_lock = threading.Lock()
_speech_callback = None


def set_speech_callback(callback):
    """Registers a listener callback: fn(is_speaking: bool, text: str)."""
    global _speech_callback
    _speech_callback = callback


def _notify_speech(is_speaking: bool, text: str = ""):
    if _speech_callback:
        try:
            _speech_callback(is_speaking, text)
        except Exception:
            pass


async def _generate_speech(text: str, output_path: str):
    """Synthesizes high-fidelity human speech using Azure Neural voice."""
    communicate = edge_tts.Communicate(text, voice=PRIYA_VOICE, rate="+0%", pitch="+0Hz")
    await communicate.save(output_path)


def speak(text: str):
    """Speaks text using ultra-realistic neural human female voice in a thread-safe manner."""
    if not text or not text.strip():
        return

    print(f"Priya: {text}", flush=True)

    with _speech_lock:
        temp_dir = tempfile.gettempdir()
        temp_mp3 = os.path.join(temp_dir, f"priya_{uuid.uuid4().hex[:8]}.mp3")

        _notify_speech(True, text)
        try:
            # 1. Synthesize audio via Edge-TTS neural engine
            asyncio.run(_generate_speech(text, temp_mp3))

            # 2. Play via pygame mixer
            if not pygame.mixer.get_init():
                try:
                    pygame.mixer.init(frequency=24000)
                except Exception:
                    pygame.mixer.init()

            pygame.mixer.music.load(temp_mp3)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(15)

            pygame.mixer.music.unload()
            try:
                if os.path.exists(temp_mp3):
                    os.remove(temp_mp3)
            except OSError:
                pass
            return

        except Exception as e:
            print(f"Neural voice notice: {e}")
            # Fallback to local voice only if internet connection is down or edge-tts fails
            try:
                import pyttsx3
                fb = pyttsx3.init()
                voices = fb.getProperty("voices")
                for v in voices:
                    v_lower = v.name.lower()
                    if "zira" in v_lower or "female" in v_lower or "eva" in v_lower or "hazel" in v_lower:
                        fb.setProperty("voice", v.id)
                        break
                fb.setProperty("rate", 175)
                fb.say(text)
                fb.runAndWait()
            except Exception:
                pass

        finally:
            _notify_speech(False, "")


def get_microphone() -> sr.Microphone:
    """Automatically selects Bluetooth earphones if connected, otherwise falls back to PC mic."""
    mic_names = sr.Microphone.list_microphone_names()
    for index, name in enumerate(mic_names):
        name_lower = name.lower()
        if (
            any(keyword in name_lower for keyword in ["headset", "bluetooth", "hands-free", "hp ro11"])
            and "bthhfenum" not in name_lower
        ):
            return sr.Microphone(device_index=index)

    return sr.Microphone()


if __name__ == "__main__":
    speak("Hello! This is my natural voice. Testing thread safe speech.")
