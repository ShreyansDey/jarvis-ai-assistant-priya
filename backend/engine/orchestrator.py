import sys

import re

import time

import random

import speech_recognition as sr

from engine.audio import speak, get_microphone, is_speaking, stop_speaking

from engine.commands import process_command

from libraries.wakewords import WAKE_WORDS

from engine.project_architect import is_in_project_mode, is_in_interactive_program_mode



_state_callback = None

_dialogue_callback = None

_is_engine_awake = False





from engine.persona_manager import (

    get_active_persona_name,

    get_active_wake_words,

    get_active_greeting,

    switch_persona

)



def set_dialogue_callback(callback):

    """Registers dialogue listener for Web HUD chat feed synchronization: fn(sender: str, text: str)."""

    global _dialogue_callback

    _dialogue_callback = callback





def set_state_callback(callback):

    """Registers state listener for UI synchronization: fn(mode: str, caption: str, metadata: dict)."""

    global _state_callback

    _state_callback = callback





def set_engine_awake(awake: bool = True):

    """Shared state updater to wake or put assistant in standby across Web HUD and terminal."""

    global _is_engine_awake

    _is_engine_awake = awake

    name = get_active_persona_name()

    if awake:

        _notify("listening", "Listening to your voice...")

    else:

        _notify("idle", f"Standing by. Say 'Hey {name}' to speak.")





def is_engine_awake() -> bool:

    """Returns True if Priya is actively awake in follow-up listening mode."""

    global _is_engine_awake

    return _is_engine_awake





def _notify_dialogue(sender: str, text: str):

    if _dialogue_callback:

        try:

            _dialogue_callback(sender, text)

        except Exception:

            pass





def _notify(mode: str, caption: str = "", metadata: dict = None):

    if _state_callback:

        try:

            _state_callback(mode, caption, metadata or {})

        except Exception:

            pass





def start_priya():

    """Main voice assistant listening and dispatch loop with continuous follow-up conversation."""

    name = get_active_persona_name()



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

    try:
        from libraries.clipboard import start_clipboard_watcher
        start_clipboard_watcher()
    except Exception:
        pass

    try:
        from libraries.activity_tracker import start_activity_tracker
        start_activity_tracker()
    except Exception:
        pass

    try:
        from libraries.hotkey_listener import start_hotkey_listener
        start_hotkey_listener()
    except Exception:
        pass



    # 3. Greet user dynamically based on time-of-day and persona

    greeting = get_active_greeting(is_startup=True)

    _notify("speaking", greeting)

    speak(greeting)

    _notify("idle", f"Standing by. Say 'Hey {name}' to speak.")



    r = sr.Recognizer()

    r.energy_threshold = 350

    r.dynamic_energy_threshold = True

    r.dynamic_energy_adjustment_damping = 0.15

    r.dynamic_energy_ratio = 1.5

    r.non_speaking_duration = 0.35

    try:

        with get_microphone() as source:

            r.adjust_for_ambient_noise(source, duration=0.8)

    except Exception:

        pass



    set_engine_awake(False)

    _printed_state = None



    while True:

        # Strict Half-Duplex: Pause listening while Priya is speaking so her own voice doesn't loop back

        if is_speaking():

            time.sleep(0.2)

            continue



        # Clamp energy threshold so loud speaker playback doesn't make Priya deaf

        if r.energy_threshold > 1000:

            r.energy_threshold = 380



        try:

            with get_microphone() as source:

                if not _is_engine_awake:

                    if _printed_state != "idle":

                        print("\n[Priya]: Standing by. Say 'Hey Priya' or type in the Web HUD...", flush=True)

                        _printed_state = "idle"

                    _notify("idle", "Standing by. Say 'Hey Priya' to speak.")

                    # Crisp 0.65s pause threshold so short commands like 'pause', 'resume' trigger instantly

                    r.pause_threshold = 0.65

                    try:

                        audio = r.listen(source, phrase_time_limit=6)  # Prevents infinite music buffering

                    except Exception:

                        continue

                else:

                    if _printed_state != "listening":

                        print("\n[Priya]: Listening for your command (follow-up mode)...", flush=True)

                        _printed_state = "listening"

                    _notify("listening", "Listening to your voice...")

                    r.pause_threshold = 0.85

                    try:

                        # Generous 14-second follow-up window so user has ample time to speak

                        audio = r.listen(source, timeout=14, phrase_time_limit=10)

                    except sr.WaitTimeoutError:

                        print("\n[Priya]: Follow-up timed out. Returning to standby.", flush=True)

                        _printed_state = "timeout"

                        set_engine_awake(False)

                        _notify("idle", "Standing by. Say 'Hey Priya' to speak.")

                        continue

                    except Exception as e:

                        # Transient microphone buffer notice - stay awake and retry

                        time.sleep(0.25)

                        continue



                try:

                    _notify("thinking", "Processing speech...")

                    text_heard = r.recognize_google(audio).lower()

                    print(f"\n[You]: {text_heard}", flush=True)

                    _notify_dialogue("user", text_heard)

                    _printed_state = "processing"

                    _notify("thinking", f'Heard: "{text_heard}"', {"heard": text_heard, "from_terminal": True})



                    # 1. Standby / Sleep commands from user (strict intent matching so questions about sleep aren't swallowed)

                    standby_intents = ["that's all", "that is all", "thank you", "thanks", "go to sleep", "sleep", "standby", "dismiss", "sleep now", "good night"]

                    text_clean = text_heard.strip(' ,.!?')

                    is_standby_cmd = (

                        text_clean in standby_intents or

                        any(text_clean == f"{w} priya" or text_clean == f"{w} priyansh" or text_clean == f"priya {w}" or text_clean == f"priyansh {w}" for w in standby_intents)

                    )

                    if is_standby_cmd:

                        speak("Going on standby. Call me if you need me!")

                        set_engine_awake(False)

                        continue



                    # 2. High-Priority Bypass (Media & Active Code Errors work in Standby without wake word)

                    if any(k in text_heard for k in [

                        # Media bypass

                        "pause", "pause the song", "pause music", "pause video",

                        "resume", "resume the song", "resume music", "unpause",

                        "next song", "next track", "skip song", "skip track",

                        "previous song", "previous track", "last song",

                        "stop", "stop it", "stop that", "stop music", "stop the music",

                        "stop song", "stop the song", "stop playing", "stop video", "stop the video",

                        "mute", "unmute",

                        # Active code error & diagnostics bypass

                        "revert", "undo", "rollback", "revert that", "undo that", "revert file",

                        "fix it", "fix the error", "fix this", "solve it", "solve the error", "auto fix",

                        "identify the error", "identify error", "identify the errors", "find the error", "find error", "find the bug",

                        "check the error", "check my code", "check for errors", "debug my code", "debug code",

                        "what is the issue", "what's the issue", "what issue", "what is wrong", "what's wrong",

                        "what happened", "what did i do wrong", "what mistake", "what was the error",

                        "what is the error", "what's the error", "explain the error", "explain the issue",

                        # Ghost mode social media & follow-up bypass

                        "check messages", "check my messages", "read messages", "who messaged", "who texted",

                        "unread messages", "whatsapp messages", "check whatsapp", "read whatsapp", "check instagram",

                        "whom i messaged", "who i messaged", "whom did i message", "who did i message",

                        "whom i texted", "who i texted", "who messaged me", "who texted me", "who messaged last",

                        "who texted last", "recent messages", "recent message", "summarize message", "my messages",

                        "my whatsapp", "whatsapp", "check my whatsapp", "anymore", "any more", "any other",

                        "next message", "next", "what else", "who else", "more messages", "more message", "check next",

                        "open whatsapp", "open then", "open it", "launch it", "have opened", "already opened",

                        "opened it", "i opened", "opened on desktop",

                        # Persona switching bypass

                        "switch to priyansh", "switch to priya", "change to priyansh", "change to priya",

                        "switch to boy", "switch to girl", "change to boy", "change to girl",

                        "boy version", "girl version", "priyansh mode", "priya mode", "priyansh", "priya",

                        # Named tactical protocols bypass

                        "protocol", "deep focus", "lockdown", "clean sweep", "veronica",

                        # Project Architect bypass

                        "build me", "build a", "create a project", "create project", "architect project", "make a python", "build python", "build a python", "make me a", "make a game", "build a game"

                    ]):

                        process_command(text_heard)

                        set_engine_awake(True)

                        continue



                    # 3. Explicit Assistant Shutdown (Will not trigger on 'turn off proactive/music/light')

                    if any(w in text_heard for w in [

                        "exit assistant", "quit assistant", "shut down assistant", "shutdown assistant",

                        "shut down", "shutdown", "go offline", "goodbye priya", "goodbye priyansh",

                        "turn off assistant", "turn off the assistant", "system exit"

                    ]):

                        speak("Goodbye! Going offline.")

                        sys.exit(0)



                    # 3. Standby Mode: Waiting for wake word

                    if not _is_engine_awake:

                        matched_wake = None

                        active_wakes = get_active_wake_words()

                        for w in sorted(active_wakes, key=len, reverse=True):

                            if w in text_heard:

                                matched_wake = w

                                break



                        if matched_wake:

                            set_engine_awake(True)

                            cmd = re.sub(rf"^.*?{re.escape(matched_wake)}\s*", "", text_heard).strip()

                            if cmd and len(cmd) > 2:

                                # User spoke wake word + command in one breath

                                process_command(cmd)

                                set_engine_awake(True)

                                _notify("listening", "Listening to your voice...")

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

                                set_engine_awake(True)

                                _notify("listening", "Listening to your voice...")



                    # 4. Active Mode: continuous back-and-forth conversation (stays awake)

                    else:

                        process_command(text_heard)

                        set_engine_awake(True)

                        _notify("listening", "Listening to your voice...")

                        # Remains awake! You can speak your next follow-up immediately.



                except sr.UnknownValueError:

                    # Did not catch words clearly; if awake, loop continues for another chance until timeout

                    pass

                except sr.RequestError as e:

                    print(f"Network error: {e}")



        except Exception as e:

            # Defensive recovery from audio stream or microphone hardware glitch

            time.sleep(0.4)

            continue

