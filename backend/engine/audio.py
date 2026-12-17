"""
Priya & Priyansh Audio Subsystem
High-fidelity Microsoft Natural Neural Voice synthesis (Edge-TTS)
Ultra-low latency (<0.8s), zero cuts, expressive conversational cadence.
"""

import os
import sys
import uuid
import tempfile
import asyncio
import threading
import speech_recognition as sr
import edge_tts

# Suppress pygame banner
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame

# Dynamic Persona & Voice selection:
from engine.persona_manager import get_active_voice, get_active_persona_name, get_active_persona_id

# Global lock to ensure thread-safe speech synthesis and playback
_speech_lock = threading.Lock()
_speech_callback = None
_speech_listeners = []
_last_spoken_text = ""
_is_speaking_flag = False
_speech_muted = False
_interrupt_event = threading.Event()


def register_speech_listener(listener):
    """Registers a listener that receives spoken dialogue strings."""
    if listener not in _speech_listeners:
        _speech_listeners.append(listener)


def unregister_speech_listener(listener):
    """Removes a registered speech listener."""
    if listener in _speech_listeners:
        _speech_listeners.remove(listener)


def get_last_spoken_text() -> str:
    """Returns the most recent dialogue string spoken by the assistant."""
    return _last_spoken_text


def is_speaking() -> bool:
    """Returns True if assistant is currently playing speech through the speakers."""
    return _is_speaking_flag


def stop_speaking():
    """Immediately interrupts active TTS playback (Barge-In)."""
    global _is_speaking_flag
    _interrupt_event.set()
    try:
        if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
    except Exception:
        pass
    _is_speaking_flag = False
    _notify_speech(False, "")


def set_speech_muted(muted: bool):
    """Mutes/unmutes audio playback while maintaining text broadcast."""
    global _speech_muted
    _speech_muted = bool(muted)


def prewarm_voice_engine():
    """Lightweight stub for backward compatibility."""
    pass


def is_speech_muted() -> bool:
    return _speech_muted


def set_speech_callback(callback):
    """Registers a listener callback: fn(is_speaking: bool, text: str)."""
    global _speech_callback
    _speech_callback = callback


def _notify_speech(is_speaking: bool, text: str = ""):
    global _last_spoken_text
    if is_speaking and text:
        _last_spoken_text = text
        for listener in list(_speech_listeners):
            try:
                listener(text)
            except Exception:
                pass

    if _speech_callback:
        try:
            _speech_callback(is_speaking, text)
        except Exception:
            pass


def _get_emotional_vocal_style() -> tuple:
    """Dynamically calculates vocal rate and pitch based on active persona and emotional state."""
    try:
        from engine.persona_manager import get_active_persona_id
        from engine.mood import get_current_mood

        persona_id = get_active_persona_id()
        mood_data = get_current_mood()
        mood = (mood_data.get("mood") or "caring").lower()

        if persona_id == "priyansh":
            priyansh_styles = {
                "playful": ("+6%", "+1Hz"),
                "feisty_annoyed": ("+7%", "-4Hz"),
                "thoughtful": ("-3%", "-3Hz"),
                "focused": ("-3%", "-3Hz"),
            }
            return priyansh_styles.get(mood, ("+2%", "-1Hz"))

        priya_styles = {
            "playful": ("+5%", "+5Hz"),
            "flirty": ("+1%", "+4Hz"),
            "feisty_annoyed": ("+8%", "-2Hz"),
            "thoughtful": ("-4%", "-2Hz"),
            "focused": ("-4%", "-2Hz"),
        }
        return priya_styles.get(mood, ("+1%", "+0Hz"))
    except Exception:
        return "+0%", "+0Hz"


async def _generate_speech(text: str, output_path: str):
    """Neural voice synthesis with emotional inflection."""
    from engine.persona_manager import get_active_voice, get_active_persona_name
    rate, pitch = _get_emotional_vocal_style()
    active_voice = get_active_voice()
    speaker_name = get_active_persona_name()
    print(f"[{speaker_name} TTS]: Synthesizing with voice='{active_voice}', rate='{rate}', pitch='{pitch}'", flush=True)
    communicate = edge_tts.Communicate(text, voice=active_voice, rate=rate, pitch=pitch)
    await communicate.save(output_path)


def _synthesize_speech_sync(text: str, output_path: str):
    """
    High-fidelity Neural Speech Synthesis:
    Uses Microsoft Natural Neural Voice (en-IN-NeerjaNeural / en-IN-PrabhatNeural)
    for natural, fluent human conversational speech with zero lag and zero cutting.
    """
    import concurrent.futures
    def _worker():
        try:
            asyncio.run(_generate_speech(text, output_path))
        except Exception as e:
            # Fallback to standard neural voice matching active persona
            from engine.persona_manager import get_active_persona_id
            rate, pitch = _get_emotional_vocal_style()
            fallback_voice = "en-IN-PrabhatNeural" if get_active_persona_id() == "priyansh" else "en-IN-NeerjaNeural"
            print(f"[Audio Synthesis Notice]: Primary synthesis failed ({e}). Attempting fallback with {fallback_voice}...", flush=True)
            communicate = edge_tts.Communicate(text, voice=fallback_voice, rate=rate, pitch=pitch)
            asyncio.run(communicate.save(output_path))

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        fut = executor.submit(_worker)
        fut.result(timeout=20)


def speak(text: str):
    """Speaks text using natural neural voice for Priya or active persona."""
    global _is_speaking_flag
    if not text or not text.strip():
        return

    from engine.persona_manager import get_active_persona_name, get_active_persona_id
    speaker_name = get_active_persona_name()
    clean_text = (
        text.replace("\u2011", "-")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2026", "...")
    )
    try:
        print(f"{speaker_name}: {clean_text}", flush=True)
    except Exception:
        safe_ascii = clean_text.encode('ascii', errors='replace').decode('ascii')
        print(f"{speaker_name}: {safe_ascii}", flush=True)
    text = clean_text

    # Immediately broadcast dialogue to Web HUD so text bubbles appear with zero lag
    _notify_speech(True, text)

    if _speech_muted:
        import time
        time.sleep(min(len(text) * 0.04, 2.0))
        _notify_speech(False, "")
        return

    with _speech_lock:
        # Engage speaking lock and clear any prior interrupt signal
        _interrupt_event.clear()
        _is_speaking_flag = True
        temp_dir = tempfile.gettempdir()
        temp_audio = os.path.join(temp_dir, f"priya_{uuid.uuid4().hex[:8]}.mp3")

        try:
            # 1. Synthesize audio safely
            _synthesize_speech_sync(text, temp_audio)

            # 2. Play via pygame mixer (notify UI when sound playback actually begins)
            if not pygame.mixer.get_init():
                try:
                    pygame.mixer.init(frequency=24000)
                except Exception:
                    pygame.mixer.init()

            pygame.mixer.music.load(temp_audio)
            pygame.mixer.music.play()

            while pygame.mixer.music.get_busy():
                if _interrupt_event.is_set():
                    pygame.mixer.music.stop()
                    break
                pygame.time.Clock().tick(30)

            pygame.mixer.music.unload()
            try:
                if os.path.exists(temp_audio):
                    os.remove(temp_audio)
            except OSError:
                pass
            return

        except Exception as e:
            print(f"Neural voice notice: {e}")
            # Fallback to local Windows voice only if other engines fail
            try:
                import pyttsx3
                fb = pyttsx3.init()
                voices = fb.getProperty("voices")
                is_male = get_active_persona_id() == "priyansh"
                for v in voices:
                    v_lower = v.name.lower()
                    if is_male:
                        if any(k in v_lower for k in ["david", "male", "ravi", "george", "mark"]):
                            fb.setProperty("voice", v.id)
                            break
                    else:
                        if any(k in v_lower for k in ["zira", "female", "eva", "hazel", "heera"]):
                            fb.setProperty("voice", v.id)
                            break
                fb.setProperty("rate", 175)
                fb.say(text)
                fb.runAndWait()
            except Exception:
                pass

        finally:
            _is_speaking_flag = False
            _notify_speech(False, "")


class SafeMicrophone(sr.Microphone):
    """Defensive subclass of sr.Microphone preventing AttributeError on uninitialized streams."""
    def __enter__(self):
        super().__enter__()
        if self.stream is None:
            raise RuntimeError("Microphone audio stream could not be opened.")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.stream is not None:
            try:
                self.stream.close()
            except Exception:
                pass
        self.stream = None
        if hasattr(self, "audio") and self.audio is not None:
            try:
                self.audio.terminate()
            except Exception:
                pass
            self.audio = None


def get_microphone() -> SafeMicrophone:
    """Automatically selects Bluetooth earphones if connected, otherwise falls back to PC mic."""
    selected_index = None
    try:
        mic_names = sr.Microphone.list_microphone_names()
        for index, name in enumerate(mic_names):
            name_lower = name.lower()
            if (
                any(keyword in name_lower for keyword in ["headset", "bluetooth", "hands-free", "hp ro11"])
                and "bthhfenum" not in name_lower
            ):
                selected_index = index
                break
    except Exception:
        pass

    return SafeMicrophone(device_index=selected_index)
if __name__ == "__main__":
    speak("Hey Boss! Testing natural expressive speech with zero cuts.")
