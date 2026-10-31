import re
import sys
import time
import threading
import webbrowser

_command_lock = threading.Lock()
_last_command = ""
_last_command_time = 0.0
from engine.audio import speak
from libraries.sitelibrary import SITES
from libraries.musiclibrary import music
from libraries.applibrary import APPS
from libraries.weather import get_weather
from libraries.dictionary import get_word_definition
from libraries.clipboard import get_clipboard_text
from libraries.media_control import (
    play_pause_media,
    next_track,
    previous_track,
    stop_media,
    play_youtube_direct,
)
from engine.apis import (
    ask_gemini, 
    dispatch_autonomous_intent, 
    start_curious_conversation, 
    auto_extract_and_remember_facts,
    explain_clipboard_content,
)
from engine.memory import recall_memories
from engine.system import (
    get_battery_status,
    get_system_performance,
    take_screenshot,
    lock_workstation,
    set_volume_percentage,
    volume_up,
    volume_down,
    toggle_mute,
    launch_application,
    close_application,
    minimize_all_windows,
    get_active_window_title,
    get_top_processes,
    kill_process_by_name,
    organize_downloads,
    search_files,
)


from engine.project_architect import (
    is_in_project_mode,
    is_in_interactive_program_mode,
    is_project_request,
    initiate_project_workflow,
    build_and_run_project,
    cancel_project_workflow,
    cancel_interactive_program_mode,
    handle_interactive_program_input,
)


def handle_open_command(command: str) -> bool:
    """Handles opening desktop applications first, then websites."""
    # 1. Try launching native desktop apps (Notepad, Calculator, etc.)
    app_response = launch_application(command)
    if app_response:
        speak(app_response)
        return True

    # 2. Try opening websites
    for site_name, url in SITES.items():
        if site_name in command:
            speak(f"Opening {site_name.capitalize()} for you.")
            webbrowser.open(url)
            return True

    speak("Sorry, I don't know how to open that yet.")
    return False


def process_command(command: str):
    """Central decision engine for routing user commands with deduplication."""
    global _last_command, _last_command_time
    clean_cmd = (command or "").strip()
    if not clean_cmd:
        return

    now = time.time()
    with _command_lock:
        if clean_cmd.lower() == _last_command.lower() and (now - _last_command_time) < 2.0:
            return
        _last_command = clean_cmd
        _last_command_time = now
    # 0. Multi-turn Project Creation State
    if is_in_project_mode():
        if any(w in command for w in ["cancel", "never mind", "stop"]):
            speak(cancel_project_workflow())
            return
        speak("Got your instructions! Architecting your project and opening Antigravity IDE now...")
        result = build_and_run_project(command)
        speak(result)
        return

    # 0.5. Interactive Program Testing Mode (e.g. testing options in a created program)
    if is_in_interactive_program_mode():
        if any(w in command for w in ["cancel", "never mind", "stop", "exit", "close"]):
            speak(cancel_interactive_program_mode())
            return
        result = handle_interactive_program_input(command)
        speak(result)
        return

    # Trigger: Project / Program Creation (Any phrase like 'build a python desktop app' or 'make the project')
    if is_project_request(command):
        speak(initiate_project_workflow(command))
        return

    # 1. Hardware & PC Diagnostics
    if "battery" in command:
        speak(get_battery_status())

    elif any(k in command for k in ["cpu", "performance", "ram", "memory", "system stats"]):
        speak(get_system_performance())

    elif "screenshot" in command:
        speak(take_screenshot())

    elif "lock" in command and any(k in command for k in ["pc", "computer", "screen", "workstation"]):
        speak(lock_workstation())

    # 1.1 Window & Desktop Management
    elif any(k in command for k in ["minimize", "minimise", "show desktop", "hide windows", "clear screen"]):
        speak(minimize_all_windows())

    elif any(k in command for k in ["active window", "current window", "which window"]):
        speak(get_active_window_title())

    # 1.2 Process & Resource Supervision
    elif any(k in command for k in ["heavy app", "heavy process", "ram hog", "memory hog", "using ram", "using memory"]):
        speak(get_top_processes())

    elif any(k in command for k in ["kill process", "end process", "terminate process"]):
        target = command.replace("kill process", "").replace("end process", "").replace("terminate process", "").strip()
        speak(kill_process_by_name(target))

    # 1.3 File System & Organization
    elif any(k in command for k in ["organize download", "organize downloads", "clean download", "clean downloads"]):
        speak(organize_downloads())

    elif "search file" in command or "find file" in command or "search for file" in command:
        query = re.sub(r".*?(?:search file|find file|search for file)s?\s*(?:named|for)?\s*", "", command).strip()
        speak(search_files(query))

    # 1.4 Clipboard Intelligence
    elif any(k in command for k in [
        "clipboard", "what did i copy", "explain what i copied",
        "check what i copied", "what's on my clipboard", "what is on my clipboard",
        "read my clipboard", "explain my clipboard", "analyze my clipboard"
    ]):
        clip_text = get_clipboard_text()
        speak(explain_clipboard_content(clip_text))

    # 2. Volume Controls (Exact percentage, Up/Down, Mute)
    elif "volume" in command or "sound" in command:
        # Check if user specified a number (e.g. "make the volume till 80", "set volume to 50", "volume 75")
        numbers = re.findall(r"\d+", command)
        if numbers:
            speak(set_volume_percentage(int(numbers[0])))
        elif any(k in command for k in ["up", "increase", "louder", "raise"]):
            speak(volume_up())
        elif any(k in command for k in ["down", "decrease", "lower", "quieter"]):
            speak(volume_down())
        elif "mute" in command or "unmute" in command:
            speak(toggle_mute())
        else:
            speak(volume_up())

    elif "mute" in command or "unmute" in command:
        speak(toggle_mute())

    # 3. Close Applications
    elif "close" in command and any(app in command for app in APPS):
        speak(close_application(command))

    # 4. Opening apps & websites
    elif "open" in command:
        handle_open_command(command)

    # 5. Global Media Controls (Play, Pause, Resume, Next, Previous) - executed silently
    elif any(k in command for k in ["pause", "pause music", "pause video", "resume", "resume music", "unpause", "play music"]):
        play_pause_media()

    elif any(k in command for k in [
        "next song", "next track", "skip song", "skip track", "next video",
        "play next song", "play the next song", "play next", "skip to next"
    ]):
        next_track()

    elif any(k in command for k in [
        "previous song", "previous track", "last song", "restart song", "prev track",
        "play previous song", "play the previous song"
    ]):
        previous_track()

    elif any(k in command for k in [
        "stop music", "stop the music", "stop the song", "stop song",
        "stop playing", "stop video", "stop the video", "band karo music"
    ]) or command.strip() in ["stop", "stop it", "stop that"]:
        stop_media()

    elif "play" in command:
        song_name = command.replace("play", "").strip()
        stop_media()  # Stop any active song/video first so two songs never play at once!
        speak(play_youtube_direct(song_name))


    #6.0 Meaning of words
    elif any(k in command for k in ["meaning of", "define", "definition of", "what does"]):
        # Extract target word using regex
        match = re.search(r"(?:meaning of|define|definition of|what does)\s+([a-zA-Z]+)", command)
        if match:
            target_word = match.group(1)
            speak(get_word_definition(target_word))
        else:
            speak("Which word would you like me to define?") 

    # 6.1 Emotional Interactions (Flirting, Soothing, Mood Checking)
    elif any(k in command for k in ["how are you feeling", "what is your mood", "kaisa mood hai", "are you angry", "are you mad"]):
        from engine.mood import get_current_mood
        st = get_current_mood()
        m = st["mood"]
        if m == "feisty_annoyed":
            speak("Honestly? I'm a bit annoyed at you right now. You keep ignoring your rest!")
        elif m == "flirty":
            speak("I'm feeling wonderful, especially now that you're talking to me.")
        elif m == "playful":
            speak("I'm feeling great and ready for some fun. What are we building next?")
        else:
            speak("I'm feeling good and ready to get things done.")

    elif any(k in command for k in ["sorry", "i am sorry", "i'm sorry", "man jao", "gussa mat karo", "don't be mad", "don't be angry", "forgive me"]):
        from engine.mood import update_mood
        update_mood(delta_affection=15, delta_patience=40, new_mood="caring", reason="Shreyans apologized warmly.")
        speak("Alright, I forgive you! Just don't make me worry so much next time, deal?")

    elif any(k in command for k in ["you are cute", "you are beautiful", "love you", "i like you", "you are amazing", "you are the best", "flirt with me", "tareef karo"]):
        from engine.mood import update_mood
        update_mood(delta_affection=25, delta_patience=20, new_mood="flirty", reason="Shreyans gave a sweet compliment.")
        speak("Keep talking like that and I might just get completely distracted from your code.")

    # 6. Proactive Mode & Syntax Sentinel Toggles
    elif any(k in command for k in ["turn on proactive", "enable proactive", "talk proactively", "start proactive"]):
        from engine.proactive_companion import set_proactive_mode
        speak(set_proactive_mode(True))

    elif any(k in command for k in ["turn off proactive", "disable proactive", "stop proactive", "quiet mode", "be quiet"]):
        from engine.proactive_companion import set_proactive_mode
        speak(set_proactive_mode(False))

    elif any(k in command for k in ["turn on code watcher", "enable syntax watcher", "enable code watcher"]):
        from engine.proactive_companion import set_syntax_sentinel
        speak(set_syntax_sentinel(True))

    elif any(k in command for k in ["turn off code watcher", "disable syntax watcher", "disable code watcher"]):
        from engine.proactive_companion import set_syntax_sentinel
        speak(set_syntax_sentinel(False))

    # 6.0 Code Error Fixing & Syntax Diagnostics
    elif any(k in command for k in [
        "fix the error", "fix it", "solve the error", "solve it",
        "correct the error", "correct it", "auto fix", "fix my code",
        "fix this error", "fix error", "solve this error", "resolve error"
    ]):
        from engine.proactive_companion import fix_current_code_issue
        speak(fix_current_code_issue())

    elif any(k in command for k in [
        "what is the issue", "what's the issue", "what issue", "issue on my screen",
        "what is the error", "what's the error", "what error", "which error",
        "what was the error", "what is wrong", "what's wrong", "what happened",
        "what did i do wrong", "what mistake", "where is the error",
        "how to solve", "how do i solve", "how to fix", "how do i fix",
        "where did i go wrong", "explain the error", "explain the issue",
        "tell me the error", "tell me what happened", "syntax error"
    ]):
        from engine.proactive_companion import explain_current_code_issue
        speak(explain_current_code_issue())

    # 6. Conversational greetings & curious dialogue
    elif any(k in command for k in ["let's talk", "let's chat", "talk to me", "ask me something", "ask me a question", "ask me questions", "ask questions", "ask question", "you can ask", "ask me anything", "get to know me", "kuch baat karo", "kotha bolo"]):
        speak(start_curious_conversation())

    elif any(k in command for k in ["what do you know about me", "what do you remember", "tell me what you know", "my profile"]):
        facts = recall_memories("Shreyans")
        if not facts:
            speak("I don't have many stored facts about you yet. Tell me what you love or how you like to work!")
        else:
            items = [f"{f['predicate'].replace('_', ' ')}: {f['object']}" for f in facts[:4]]
            speak(f"Here is what I remember about you: {', '.join(items)}.")

    elif "hello" in command or "hey" in command:
        speak("Hey! I'm listening.")
    elif "kemon acho" in command:
        speak("Ami bhalo achi! Apni kemon achen?")
    elif "tum kya kar rahe ho" in command:
        speak("Main aapki help karne ke liye taiyaar hoon.")

    # 7. Weather check
    elif "weather" in command:
        words = command.split()
        city = "Kolkata"  # Default city
        if "in" in words:
            city_index = words.index("in") + 1
            if city_index < len(words):
                city = words[city_index]

        report = get_weather(city)
        speak(report)

    # 7.1 Word Definition & Vocabulary
    elif any(k in command for k in ["meaning of", "define", "definition of", "what does"]):
        match = re.search(r"(?:meaning of|define|definition of|what does)\s+([a-zA-Z]+)", command)
        if match:
            target_word = match.group(1)
            speak(get_word_definition(target_word))
        else:
            speak("Which word would you like me to define?")

    # 8. Complete Assistant Shutdown (Explicit phrases only)
    elif any(w in command for w in [
        "exit assistant", "quit assistant", "shut down", "shutdown", 
        "go offline", "goodbye priya", "turn off assistant", "system exit"
    ]):
        speak("Goodbye! Going offline.")
        sys.exit(0)

    # 9. Autonomous Intent Dispatcher (Universal Brain)
    else:
        intent = dispatch_autonomous_intent(command)
        action = intent.get("action", "chat")
        params = intent.get("params", {})

        if action == "organize_downloads":
            speak(organize_downloads())
        elif action == "minimize_all_windows":
            speak(minimize_all_windows())
        elif action == "get_active_window":
            speak(get_active_window_title())
        elif action == "get_top_processes":
            speak(get_top_processes())
        elif action == "kill_process":
            speak(kill_process_by_name(params.get("process_name", "")))
        elif action == "search_files":
            speak(search_files(params.get("query", command)))
        elif action == "take_screenshot":
            speak(take_screenshot())
        elif action == "lock_pc":
            speak(lock_workstation())
        elif action == "set_volume":
            speak(set_volume_percentage(params.get("percent", 50)))
        elif action == "get_battery":
            speak(get_battery_status())
        elif action == "get_system_perf":
            speak(get_system_performance())
        elif action == "create_project":
            speak(initiate_project_workflow(params.get("request", command)))
        elif action == "weather":
            speak(get_weather(params.get("city", "Kolkata")))
        elif action == "get_definition":
            speak(get_word_definition(params.get("word", "")))
        elif action == "explain_clipboard":
            clip_text = get_clipboard_text()
            speak(explain_clipboard_content(clip_text))
        elif action == "media_play_pause":
            speak(play_pause_media())
        elif action == "media_next":
            speak(next_track())
        elif action == "media_prev":
            speak(previous_track())
        elif action == "play_music":
            speak(play_youtube_direct(params.get("song_name", command)))
        else:
            # Natural conversational reply
            speech = intent.get("speech") or ask_gemini(command)
            speak(speech)


