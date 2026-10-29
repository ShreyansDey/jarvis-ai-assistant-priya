import os
import asyncio
import speech_recognition as sr
import edge_tts

# Suppress pygame banner
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame

# Natural human female voice:
# "en-IN-NeerjaNeural" -> Warm, articulate, realistic human voice with authentic cadence
# "en-US-AvaMultilingualNeural" -> Expressive conversational voice
PRIYA_VOICE = "en-IN-NeerjaNeural"


async def _generate_speech(text: str, output_path: str):
    """Synthesizes high-fidelity human speech using Azure Neural voice."""
    communicate = edge_tts.Communicate(text, voice=PRIYA_VOICE, rate="+0%", pitch="+0Hz")
    await communicate.save(output_path)


def speak(text: str):
    """Speaks text using ultra-realistic neural human female voice."""
    print(f"Priya: {text}")
    temp_mp3 = "priya_speech.mp3"

    try:
        # 1. Synthesize audio via Edge-TTS neural engine
        asyncio.run(_generate_speech(text, temp_mp3))

        # 2. Play via pygame mixer
        if not pygame.mixer.get_init():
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
        print(f"Neural voice error: {e}")

    # Fallback to local voice only if internet connection is down
    try:
        import pyttsx3
        fb = pyttsx3.init()
        fb.say(text)
        fb.runAndWait()
    except Exception:
        pass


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
    speak("Hello Shreyans! This is my new natural human voice. How do I sound to you now?")
