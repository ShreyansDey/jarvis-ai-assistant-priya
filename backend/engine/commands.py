import os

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

from libraries.ghost_notifications import get_suggested_app, set_suggested_app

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

    get_brightness,

    set_brightness,

    adjust_brightness,

    get_power_plan,

    set_power_plan,

    emergency_memory_flush,

    execute_shell_command,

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

    """Handles opening desktop applications first, then websites, with contextual follow-up awareness."""

    cmd_lower = command.lower().strip()



    # 0. Contextual follow-up opening (e.g. "open then", "launch it", "open it", "open")

    from libraries.ghost_notifications import get_suggested_app, set_suggested_app

    suggested = get_suggested_app()

    if cmd_lower in ["open then", "open it", "launch it", "start it", "open", "open that", "then open", "open it then", "launch"]:

        target = suggested or "whatsapp"

        set_suggested_app(None)

        app_response = launch_application(target)

        if app_response:

            speak(app_response)

            return True

        elif target in SITES:

            webbrowser.open(SITES[target])

            speak(f"Opening {target.title()} for you.")

            return True



    # 1. Try launching native desktop apps (Notepad, Calculator, WhatsApp, etc.)

    app_response = launch_application(command)

    if app_response:

        speak(app_response)

        return True



    # 2. Try opening websites

    for site_name, url in SITES.items():

        if site_name in cmd_lower:

            speak(f"Opening {site_name.capitalize()} for you.")

            webbrowser.open(url)

            return True



    # 3. Dynamic Fallback: Automatically deduce domain or open website

    query = re.sub(r"^(?:open|launch|start|go to)\s+", "", cmd_lower).strip()

    clean_target = re.sub(r"[^a-zA-Z0-9_-]", "", query)

    if clean_target and len(clean_target) > 2:

        url = f"https://www.{clean_target}.com"

        speak(f"Opening {query.title()} for you.")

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

    clean_norm = clean_cmd.strip('?.! ').lower()

    last_norm = (_last_command or "").strip('?.! ').lower()

    with _command_lock:

        if clean_norm == last_norm and (now - _last_command_time) < 3.0:

            return

        _last_command = clean_cmd

        _last_command_time = now



    # Evaluate dynamic emotional reactions (patience drop on spam/rudeness, boost on compliments/thanks)

    try:

        from engine.mood import process_interaction_mood

        process_interaction_mood(clean_cmd)

    except Exception:

        pass

    # 0. Multi-turn Project Creation State (Guarded against Modal Traps)

    if is_in_project_mode():

        if any(w in command for w in ["cancel", "never mind", "stop", "forget it", "no", "nah", "exit", "quit"]):

            speak(cancel_project_workflow())

            return

        cmd_lower = command.lower().strip()

        is_escape_query = (

            any(cmd_lower.startswith(q) for q in ["what", "who", "how", "why", "where", "when", "tell me", "explain", "search", "check", "open", "close", "mute", "unmute", "take a screenshot", "battery", "hack"])

            or any(cmd_lower == w for w in ["screenshot", "battery", "vitals", "time", "date"])

        )

        if is_escape_query:

            cancel_project_workflow()

            # Fall through to process as normal command rather than trapping the user

        else:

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

        words = command.strip().split()

        project_specs = [

            "snake", "game", "calculator", "app", "bot", "tool", "website",

            "dashboard", "visualisation", "visualization", "desktop app",

            "script", "program", "code", "reverse", "function", "algorithm",

            "solution", "scraper", "automation", "factorial", "palindrome"

        ]

        if len(words) >= 4 and any(spec in command.lower() for spec in project_specs):

            speak("Got your instructions! Architecting your project and opening Antigravity IDE now...")

            result = build_and_run_project(command)

            speak(result)

            return

        speak(initiate_project_workflow(command))

        return



    # 1. Hardware & PC Diagnostics

    if (any(k in command for k in ["battery status", "battery percent", "battery percentage", "battery level", "battery charge", "check battery", "how much battery", "battery remaining", "battery life"]) or command.strip() in ["battery", "my battery", "pc battery", "laptop battery"]):

        speak(get_battery_status())



    elif (

        any(k in command for k in [

            "system stats", "system performance", "pc performance",

            "check ram", "ram usage", "how much ram", "ram percent",

            "check cpu", "cpu usage", "how much cpu", "cpu percent",

            "memory usage", "check memory", "how much memory", "memory percent",

            "system vitals", "pc vitals", "hardware stats", "system status"

        ])

        or command.strip() in ["cpu", "ram", "performance", "system stats", "vitals"]

    ):

        speak(get_system_performance())



    elif (any(k in command for k in ["take screenshot", "take a screenshot", "capture screenshot", "capture screen", "screenshot this", "screen shot", "snap screen"]) or command.strip() in ["screenshot", "take screenshot"]):

        speak(take_screenshot())

    # 1.05 Screen OCR & Compiler Error Inspector (G4)
    elif any(k in command for k in [
        "look at my screen", "read my screen", "error on my screen",
        "what is on my screen", "whats on my screen", "what's on my screen",
        "inspect my screen", "check my screen", "read the screen", "analyze my screen"
    ]):
        from engine.apis import analyze_screen_with_gemini
        speak(analyze_screen_with_gemini(command))



    # 1.1 Local System Time & Date (Instant Offline Response)

    elif any(re.search(rf"\b{k}\b", command) for k in [

        "what time is it", "what is the time", "what's the time", "current time",

        "tell me the time", "time right now", "time now", "tell time",

        "what is today's date", "what is today date", "what is the date",

        "what's today's date", "what's the date", "today's date", "today date",

        "current date", "what day is it", "what day is today"

    ]) or command.strip() in ["time", "date", "clock"]:

        from datetime import datetime

        now = datetime.now()

        if any(d in command for d in ["date", "day"]):

            speak(f"Today is {now.strftime('%A, %B %d, %Y')}, Boss.")

        else:

            time_str = now.strftime("%I:%M %p").lstrip("0")

            speak(f"It is {time_str} right now, Boss.")



    # 1.2 Web & Google Search

    elif any(re.search(rf"\b{k}\b", command) for k in [

        "search google for", "search on google for", "google search for",

        "google search", "search google", "search the web for",

        "search duckduckgo for", "browse for"

    ]):

        query = re.sub(

            r".*?(?:search google for|search on google for|google search for|google search|search google|search the web for|search duckduckgo for|browse for)\s*",

            "", command, flags=re.IGNORECASE

        ).strip()

        if query:

            import urllib.parse

            encoded = urllib.parse.quote_plus(query)

            url = f"https://www.google.com/search?q={encoded}"

            webbrowser.open(url)

            speak(f"Searching Google for {query}, Boss.")

        else:

            webbrowser.open("https://www.google.com")

            speak("Opening Google search for you, Boss.")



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



    # 1.25 Voice-Activated Timers & Reminders
    elif any(k in command for k in [
        "remind me in", "set a timer", "set timer", "pomodoro",
        "active timers", "list timers", "cancel timer", "cancel all timers"
    ]):
        from libraries.timers import set_timer_or_reminder, list_active_timers, cancel_all_timers
        if "cancel" in command:
            speak(cancel_all_timers())
        elif any(k in command for k in ["list", "active", "check", "what timers"]):
            speak(list_active_timers())
        else:
            speak(set_timer_or_reminder(command))

    # 1.3 Proactive Activity & Focus Timeline
    elif any(k in command for k in [
        "focus summary", "activity summary", "what have i been working on",
        "how long did i spend", "app usage", "screen time"
    ]):
        from libraries.activity_tracker import get_activity_summary
        speak(get_activity_summary(command))

    # 1.35 Semantic Memory Search & Recall (H5)
    elif any(k in command for k in [
        "what did i tell you about", "recall what i said about",
        "search my memory", "search memory for", "do you remember when i"
    ]):
        from engine.memory import semantic_recall
        speak(semantic_recall(command))

    # 1.95 Smart Clipboard History & Restore
    elif any(k in command for k in [
        "clipboard history", "what did i copy", "restore clipboard",
        "previous copy", "second last copy", "search clipboard", "search my clipboard"
    ]):
        from libraries.clipboard import get_clipboard_history_summary, restore_clipboard_item
        if any(k in command for k in ["restore", "previous", "second last", "third", "search", "find"]):
            speak(restore_clipboard_item(command))
        else:
            speak(get_clipboard_history_summary())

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

    # 2.3 Display & Power Governor (B5)
    elif any(k in command for k in ["brightness", "dim screen", "dim the screen", "brighten screen"]):
        numbers = re.findall(r"\d+", command)
        if numbers:
            speak(set_brightness(int(numbers[0])))
        elif any(k in command for k in ["up", "increase", "higher", "brighten", "more"]):
            speak(adjust_brightness(15))
        elif any(k in command for k in ["down", "decrease", "lower", "dim", "less"]):
            speak(adjust_brightness(-15))
        else:
            curr = get_brightness()
            speak(f"Current screen brightness is at {curr} percent, Boss." if curr >= 0 else "I couldn't read brightness on this display, Boss.")

    elif any(k in command for k in ["power plan", "power mode", "power profile", "high performance mode", "power saver", "balanced mode"]):
        if any(k in command for k in ["what", "current", "check", "status"]):
            speak(get_power_plan())
        else:
            speak(set_power_plan(command))

    elif any(k in command for k in ["flush memory", "free up ram", "free ram", "clear ram", "memory flush", "optimize memory", "ram cleanup"]):
        speak(emergency_memory_flush())

    # 2.35 Arbitrary Shell Execution / Host Guardian (B6)
    elif any(k in command for k in [
        "run command", "execute command", "run powershell", "execute powershell",
        "run terminal command", "execute shell"
    ]) or command.strip().startswith("powershell "):
        speak(execute_shell_command(command))



    # 2.4 Stark Authorization Override (D2)
    elif any(k in command for k in ["override protocol", "i authorize it", "proceed anyway", "confirm protocol", "authorize protocol"]):
        from libraries.protocols import authorize_pending_protocol
        speak(authorize_pending_protocol())

    # 2.5 Named Tactical Protocols (J.A.R.V.I.S. Protocol Engine)

    elif "protocol" in command or any(p in command for p in ["deep focus", "clean sweep", "veronica", "focus mode", "code mode", "code red", "emergency dump"]):

        from libraries.protocols import execute_protocol

        speak(execute_protocol(command))

    # 2.55 Custom Multi-Step Routine Macros
    elif any(r in command for r in ["morning routine", "coding routine", "dev routine", "night routine", "bedtime routine"]):
        from libraries.protocols import execute_routine
        speak(execute_routine(command))



    # 3. Close Applications

    elif any(verb in command for verb in ["close", "terminate", "kill app"]) and any(re.search(rf"\b{re.escape(app)}\b", command) for app in APPS):

        speak(close_application(command))



    # 3.5 User confirmation that an app was opened (e.g. "I have opened it in my desktop", "already opened", "opened it")

    elif get_suggested_app() and any(k in command for k in [

        "have opened", "already opened", "opened it", "i opened", "opened on desktop",

        "opened in my desktop", "opened in desktop", "opened whatsapp", "opened instagram",

        "opened telegram", "khol diya", "open kar diya"

    ]) and not any(w in command for w in [".py", ".js", "file", "code", "orchestrator", "server", "main", "where to", "how to", "improve", "review"]):

        from libraries.ghost_notifications import announce_ghost_messages

        target_app = get_suggested_app()

        set_suggested_app(None)

        app_label = target_app.capitalize()

        speak(f"Awesome Boss! Inspecting {app_label} in ghost mode now...")

        speak(announce_ghost_messages(f"check {target_app}"))



    # 4. Opening apps & websites (strictly imperative open commands)

    elif re.search(r'^(?:open|launch|start|go to)\s+', command.strip(), re.IGNORECASE) or (any(re.search(rf"\b{v}\b", command) for v in ["launch", "open"]) and any(app in command.lower() for app in APPS)):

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



    elif re.search(r'^(?:play|stream)\b', command.strip()) or any(k in command for k in ["play song", "play music", "play track"]):

        song_name = re.sub(r'^(?:play|stream)\s*(?:song|music|track)?\s*', '', command.strip(), flags=re.IGNORECASE).strip()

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

        update_mood(delta_affection=15, delta_patience=40, new_mood="caring", reason="User apologized warmly.")

        speak("Alright, I forgive you! Just don't make me worry so much next time, deal?")



    elif any(k in command for k in ["you are cute", "you are beautiful", "love you", "i like you", "you are amazing", "you are the best", "flirt with me", "tareef karo"]):

        from engine.mood import update_mood

        update_mood(delta_affection=25, delta_patience=20, new_mood="flirty", reason="User gave a sweet compliment.")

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



    # 5.8 Persona & Voice Switching (Priya vs Priyansh)

    elif (

        any(k in command for k in [

            "switch to priyansh", "switch to priya", "change to priyansh", "change to priya",

            "switch to boy", "switch to girl", "change to boy", "change to girl",

            "switch to male", "switch to female", "change to male", "change to female",

            "boy version", "girl version", "male version", "female version",

            "priyansh mode", "priya mode", "become priyansh", "become priya",

            "turn into priyansh", "turn into priya", "priyansh bano", "priya bano",

            "switch voice to priyansh", "switch voice to priya",

            "change voice to priyansh", "change voice to priya",

            "switch persona to priyansh", "switch persona to priya",

            "change persona to priyansh", "change persona to priya"

        ])

        or (

            any(w in command for w in ["switch", "change", "convert", "turn", "become", "swap", "activate", "set"])

            and any(p in command for p in ["priyansh", "priya", "boy", "girl", "male", "female", "brother", "guy", "ladka", "ladki"])

        )

    ):

        from engine.persona_manager import switch_persona

        speak(switch_persona(command))



    # 5.9 Rollback / Undo Last File Modification

    elif any(k in command for k in [

        "revert", "undo", "rollback", "revert that", "undo that", "revert file",

        "rollback file", "restore file", "undo changes", "revert changes", "undo change"

    ]):

        from engine.revert_manager import revert_last_file_change

        speak(revert_last_file_change())



    # 5.90 Android Phone Synchronization (E5)
    elif any(k in command for k in [
        "phone battery", "android battery", "phone notifications", "my phone", "on my phone"
    ]):
        from libraries.android_bridge import handle_phone_command
        speak(handle_phone_command(command))

    # 5.91 MCP (Model Context Protocol) Tool Bridge
    elif any(k in command for k in ["mcp servers", "list mcp", "mcp tools", "run mcp tool"]):
        from libraries.mcp_bridge import list_mcp_servers, list_mcp_tools
        if "tools" in command:
            parts = command.split()
            srv = parts[-1] if parts else ""
            speak(list_mcp_tools(srv))
        else:
            speak(list_mcp_servers())

    # 5.92 Automated Git Command Officer (F5)
    elif any(k in command for k in [
        "git status", "git log", "recent commits", "last commit",
        "create branch", "create git branch", "new branch", "git commit", "git push"
    ]):
        from libraries.git_officer import handle_git_command
        speak(handle_git_command(command))

    # 5.93 B.Sc. CS Multi-Language Toolchain (F3)
    elif re.search(r"\b(compile|run|execute)\b", command) and re.search(r"[A-Za-z0-9_./\\-]+\.(?:cpp|cc|c|java|py)\b", command, re.IGNORECASE):
        from libraries.code_runner import compile_and_run_file
        speak(compile_and_run_file(command))

    # 5.94 DSA Problem Solver & Visualizer (F4)
    elif any(k in command for k in [
        "dsa", "time complexity", "space complexity", "visualize algorithm",
        "ascii diagram", "binary search", "merge sort", "quick sort",
        "dijkstra", "dynamic programming", "linked list", "binary tree", "graph traversal"
    ]):
        from libraries.dsa_helper import solve_and_visualize_dsa
        speak(solve_and_visualize_dsa(command))

    # 5.945 LaTeX & College Assignment Formatter (F6)
    elif any(k in command for k in ["latex", "college assignment", "lab report", "format assignment"]):
        from libraries.dsa_helper import generate_latex_assignment
        speak(generate_latex_assignment(command))

    # 5.95 Code Review, Architecture Improvement & Follow-up

    elif any(k in command for k in [

        "check the entire codebase", "check codebase", "audit codebase", "audit our codebase",

        "audit project", "other errors in our codebase", "errors in our codebase",

        "errors in the codebase", "errors in our project", "find errors in the codebase",

        "find bugs in the codebase", "scan codebase", "scan the codebase"

    ]):

        from engine.proactive_companion import audit_entire_codebase

        speak(audit_entire_codebase(command))



    elif any(k in command for k in [

        "tell me how to do it", "how will i do it", "how do i do it", "ok tell me how to do it",

        "tell me exactly where to do what", "where to do what", "where do i change what",

        "where do i do what", "show me how to do it", "show me where to do what",

        "give me the exact code", "where should i put it", "what lines do i change"

    ]):

        from engine.proactive_companion import handle_code_follow_up

        speak(handle_code_follow_up(command))



    elif any(k in command for k in [

        "where to improve", "how to improve", "what to improve", "where do i improve",

        "tell me where to improve", "tell me what to improve", "review code",

        "review my code", "review file", "review orchestrator", "review server",

        "improve code", "improve my code", "code review", "refactor code",

        "refactor orchestrator", "how can i improve", "code improvement", "what should i improve"

    ]):

        from engine.proactive_companion import review_code_or_file

        speak(review_code_or_file(command))



    # 6.0 Code Error Fixing & Syntax Diagnostics

    elif any(k in command for k in [

        "fix the error", "fix it", "solve the error", "solve it",

        "correct the error", "correct it", "auto fix", "fix my code",

        "fix this error", "fix error", "solve this error", "resolve error", "fix code", "fix this"

    ]):

        from engine.proactive_companion import agentic_fix_code

        speak(agentic_fix_code(command))



    elif any(k in command for k in [

        "identify the error", "identify error", "identify the errors", "identify errors",

        "find the error", "find error", "find the bug", "find bug",

        "check the error", "check my code", "check for error", "check for errors", "check code",

        "debug my code", "debug code", "diagnose error", "diagnose code",

        "what is the issue", "what's the issue", "what issue", "issue on my screen",

        "what is the error", "what's the error", "what error", "which error",

        "what was the error", "what is wrong with my code", "what's wrong with my code",

        "what is wrong", "what's wrong", "what happened",

        "what did i do wrong", "what mistake", "where is the error",

        "how to solve", "how do i solve", "how to fix", "how do i fix",

        "where did i go wrong", "explain the error", "explain the issue",

        "tell me the error", "tell me what happened", "syntax error"

    ]):

        from engine.proactive_companion import diagnose_code_or_syntax_error

        speak(diagnose_code_or_syntax_error(command))



    # 6.1 Confidential Ghost Mode Social Media & Message Reader (WhatsApp, Instagram, Telegram, Discord)

    elif any(k in command for k in [

        "check message", "check messages", "read message", "read messages",

        "who messaged", "who texted", "any message", "any messages",

        "unread message", "unread messages", "whatsapp message", "whatsapp messages",

        "instagram message", "instagram messages", "insta message", "insta messages",

        "check whatsapp", "read whatsapp", "check instagram", "read instagram",

        "for instagram", "on instagram", "for insta", "on insta", "check insta",

        "for telegram", "on telegram", "check telegram", "telegram message",

        "for discord", "on discord", "check discord", "discord message",

        "for whatsapp", "on whatsapp", "my whatsapp", "check my whatsapp",

        "anymore", "any more", "any other", "next message", "next", "what else",

        "who else", "more message", "more messages", "anything else", "check next",

        "ghost mode message", "ninja mode message", "who sent message", "who sent me",

        "whom i messaged", "who i messaged", "whom did i message", "who did i message",

        "whom i texted", "who i texted", "last person i messaged", "last person i texted",

        "who messaged me last", "who texted me last", "recent messages", "recent message",

        "summarize message", "summarize messages", "summary of message", "summary of messages",

        "what are my messages", "check my chats", "recent chats", "what did they say", "what did they tell"

    ]):

        from libraries.ghost_notifications import announce_ghost_messages

        speak(announce_ghost_messages(command))



    # 6.2 Autonomous Email Assistant (Gmail Web / System Mailer)

    elif any(k in command for k in [

        "mail to", "send email", "send an email", "send mail", "write an email",

        "compose email", "compose an email", "email to", "send a mail", "write email"

    ]):

        from libraries.email_assistant import compose_email

        speak(compose_email(command))



    # 6.3 Autonomous ChatGPT Bridge

    elif any(k in command for k in [

        "ask chatgpt", "search on chatgpt", "open chatgpt", "tell chatgpt", "chatgpt se pucho"

    ]):

        from libraries.chatgpt_bridge import ask_chatgpt

        speak(ask_chatgpt(command))



    # 6. Conversational greetings & curious dialogue

    elif any(k in command for k in ["let's talk", "let's chat", "talk to me", "ask me something", "ask me a question", "ask me questions", "ask questions", "ask question", "you can ask", "ask me anything", "get to know me", "kuch baat karo", "kotha bolo"]):

        speak(start_curious_conversation())



    elif any(k in command for k in ["what do you know about me", "what do you remember", "tell me what you know", "my profile"]):

        facts = recall_memories()

        if not facts:

            speak("I don't have many stored facts about you yet. Tell me what you love or how you like to work!")

        else:

            items = [f"{f['predicate'].replace('_', ' ')}: {f['object']}" for f in facts[:4]]

            speak(f"Here is what I remember about you: {', '.join(items)}.")



    elif re.search(r'^(?:hello|hey|hi|good\s*(?:morning|afternoon|evening))\b', command.strip(), flags=re.IGNORECASE):

        clean_content = re.sub(

            r'^(?:hey|hello|hi|good\s*(?:morning|afternoon|evening))\s*(?:priya|priyansh|there|boss)?\s*[,.:;!-]*\s*',

            '',

            command.strip(),

            flags=re.IGNORECASE

        ).strip()

        if clean_content:

            _last_command = ""

            process_command(clean_content)

        else:

            from engine.persona_manager import get_active_greeting

            speak(get_active_greeting(is_startup=False))

    elif "kemon acho" in command:

        speak("Ami bhalo achi! Apni kemon achen?")

    elif "tum kya kar rahe ho" in command:

        speak("Main aapki help karne ke liye taiyaar hoon.")



    # 6.32 Google Dorking Engine (C5)
    elif any(k in command for k in [
        "google dork", "dork ", "filetype:pdf", "find pdf", "research paper", "search edu", "syllabus pdf"
    ]):
        from libraries.web_research import run_google_dork
        speak(run_google_dork(command))

    # 6.35 Open-Web Search & Dossier Compiler (C1)
    elif any(k in command for k in [
        "compile a dossier", "compile dossier", "dossier on",
        "search the web for", "look up online", "web search for", "research "
    ]):
        from libraries.web_research import compile_web_dossier
        speak(compile_web_dossier(command))

    # 6.4 Network & Wi-Fi Sentinel (C3)
    elif any(k in command for k in [
        "check my wifi", "check wifi", "wifi status", "wi-fi status", "signal strength",
        "network scan", "scan my network", "network status", "what is my ip", "my ip address",
        "public ip", "local ip", "connected devices", "open ports"
    ]):
        from libraries.network_sentinel import run_network_sentinel
        speak(run_network_sentinel(command))

    # 6.45 Breach & Credential Leak Alert (C4)
    elif any(k in command for k in [
        "breach", "data leak", "email leaked", "was my email",
        "check email security", "pwned", "credential leak"
    ]):
        from libraries.osint import check_email_breach
        speak(check_email_breach(command))

    # 6.5 OSINT Digital Footprint Sentinel

    elif any(k in command for k in [

        "where is my info", "where is my information", "where is my data",

        "digital footprint", "osint", "exposed on the internet",

        "exposed on internet", "leaked on the internet", "leaked on internet",

        "published on the internet", "find my info online", "scan my digital footprint"

    ]):

        from libraries.osint import perform_full_osint_audit, format_osint_speech_summary

        from engine.background_tasks import dispatch_background_task



        target_match = re.search(r'(?:for|of|on)\s+([a-zA-Z0-9_-]+)', command)

        target_handle = target_match.group(1).strip() if target_match else (os.getenv("GITHUB_USERNAME") or os.getenv("USER_NICKNAME") or "ShreyansDey")

        target_name = os.getenv("USER_NAME", "Shreyans")



        def _run_scan():

            audit = perform_full_osint_audit(target_name=target_name, target_handle=target_handle)

            return format_osint_speech_summary(audit)



        dispatch_background_task(

            task_name="digital_footprint_scan",

            task_fn=_run_scan,

            user_prompt="Where is my info exposed on the internet?",

            estimated_seconds=15,

            custom_intro="I'm running a digital footprint scan across the web for you now, Boss. It will take around 15 seconds. Feel free to keep chatting or working with me while I run this!"

        )



    # 7. Weather check

    elif (any(k in command for k in ["weather forecast", "check weather", "what is the weather", "what's the weather", "weather in", "weather of", "weather today", "how is the weather", "temperature in", "temperature of", "temperature today"]) or command.strip() in ["weather", "check weather"]):

        words = command.split()

        city = os.getenv("DEFAULT_CITY", "Kolkata")

        if "in" in words:

            city_index = words.index("in") + 1

            if city_index < len(words):

                city = words[city_index]



        report = get_weather(city)

        speak(report)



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

        elif action == "inspect_screen":

            from engine.apis import analyze_screen_with_gemini

            speak(analyze_screen_with_gemini(params.get("query", command)))

        elif action == "lock_pc":

            speak(lock_workstation())

        elif action == "set_volume":

            speak(set_volume_percentage(params.get("percent", 50)))

        elif action == "set_brightness":

            speak(set_brightness(params.get("percent", 70)))

        elif action == "set_power_plan":

            speak(set_power_plan(params.get("mode", "balanced")))

        elif action == "flush_memory":

            speak(emergency_memory_flush())

        elif action == "run_shell":

            speak(execute_shell_command(params.get("command", command)))

        elif action == "run_routine":

            from libraries.protocols import execute_routine

            speak(execute_routine(params.get("query", command)))

        elif action == "activity_summary":

            from libraries.activity_tracker import get_activity_summary

            speak(get_activity_summary(params.get("query", command)))

        elif action == "search_memory":

            from engine.memory import semantic_recall

            speak(semantic_recall(params.get("query", command)))

        elif action == "mcp_tool":

            from libraries.mcp_bridge import list_mcp_servers, list_mcp_tools, call_mcp_tool

            srv = params.get("server", "")

            tool = params.get("tool", "")

            if srv and tool:

                speak(call_mcp_tool(srv, tool, params.get("arguments")))

            elif srv:

                speak(list_mcp_tools(srv))

            else:

                speak(list_mcp_servers())

        elif action == "android_sync":

            from libraries.android_bridge import handle_phone_command

            speak(handle_phone_command(params.get("query", command)))

        elif action == "get_battery":

            speak(get_battery_status())

        elif action == "get_system_perf":

            speak(get_system_performance())

        elif action == "create_project":

            speak(initiate_project_workflow(params.get("request", command)))

        elif action == "weather":

            speak(get_weather(params.get("city", os.getenv("DEFAULT_CITY", "Kolkata"))))

        elif action == "get_definition":

            speak(get_word_definition(params.get("word", "")))

        elif action == "switch_persona":

            from engine.persona_manager import switch_persona

            speak(switch_persona(params.get("target", command)))



        elif action == "explain_clipboard":

            clip_text = get_clipboard_text()

            speak(explain_clipboard_content(clip_text))

        elif action == "clipboard_history":

            from libraries.clipboard import get_clipboard_history_summary, restore_clipboard_item

            q = params.get("query", command)

            if any(k in q.lower() for k in ["restore", "previous", "second", "third", "search", "find"]):

                speak(restore_clipboard_item(q))

            else:

                speak(get_clipboard_history_summary())

        elif action == "set_timer":

            from libraries.timers import set_timer_or_reminder, list_active_timers, cancel_all_timers

            q = params.get("query", command)

            if "cancel" in q.lower():

                speak(cancel_all_timers())

            elif any(k in q.lower() for k in ["list", "active", "check"]):

                speak(list_active_timers())

            else:

                speak(set_timer_or_reminder(q))

        elif action == "diagnose_code":

            from engine.proactive_companion import diagnose_code_or_syntax_error

            speak(diagnose_code_or_syntax_error(params.get("code_or_query", command)))

        elif action == "fix_code":

            from engine.proactive_companion import agentic_fix_code

            speak(agentic_fix_code(params.get("code_or_query", command)))

        elif action == "git_command":

            from libraries.git_officer import handle_git_command

            speak(handle_git_command(params.get("query", command)))

        elif action == "run_code_file":

            from libraries.code_runner import compile_and_run_file

            speak(compile_and_run_file(params.get("file", command)))

        elif action == "solve_dsa":

            from libraries.dsa_helper import solve_and_visualize_dsa

            speak(solve_and_visualize_dsa(params.get("query", command)))

        elif action == "format_latex":

            from libraries.dsa_helper import generate_latex_assignment

            speak(generate_latex_assignment(params.get("query", command)))

        elif action == "revert_code":

            from engine.revert_manager import revert_last_file_change

            speak(revert_last_file_change())

        elif action == "google_dork":
            from libraries.web_research import run_google_dork
            speak(run_google_dork(params.get("query", command)))

        elif action == "web_research":
            from libraries.web_research import compile_web_dossier
            speak(compile_web_dossier(params.get("query", command)))

        elif action == "network_scan":
            from libraries.network_sentinel import run_network_sentinel
            speak(run_network_sentinel(params.get("query", command)))

        elif action == "check_email_breach":

            from libraries.osint import check_email_breach

            speak(check_email_breach(params.get("email", command)))

        elif action == "osint_scan":

            from libraries.osint import perform_full_osint_audit, format_osint_speech_summary

            from engine.background_tasks import dispatch_background_task



            target_param = params.get("target") or params.get("handle")

            target_match = re.search(r'(?:for|of|on)\s+([a-zA-Z0-9_-]+)', command)

            target_handle = target_param or (target_match.group(1).strip() if target_match else None) or os.getenv("GITHUB_USERNAME") or os.getenv("USER_NICKNAME") or "ShreyansDey"

            target_name = os.getenv("USER_NAME", "Shreyans")



            def _run_scan():

                audit = perform_full_osint_audit(target_name=target_name, target_handle=target_handle)

                return format_osint_speech_summary(audit)



            dispatch_background_task(

                task_name="digital_footprint_scan",

                task_fn=_run_scan,

                user_prompt=command,

                estimated_seconds=15,

                custom_intro="I'm scanning the web for your public digital footprint now, Boss. It should take about 15 seconds. Feel free to keep chatting with me while I investigate!"

            )

        elif action == "media_play_pause":

            speak(play_pause_media())

        elif action == "media_next":

            speak(next_track())

        elif action == "media_prev":

            speak(previous_track())

        elif action == "play_music":

            speak(play_youtube_direct(params.get("song_name", command)))

        elif action == "check_messages":

            from libraries.ghost_notifications import announce_ghost_messages

            speak(announce_ghost_messages(params.get("query", command)))

        elif action == "send_email":

            from libraries.email_assistant import compose_email

            speak(compose_email(params.get("command", command)))

        elif action == "ask_chatgpt":

            from libraries.chatgpt_bridge import ask_chatgpt

            speak(ask_chatgpt(params.get("prompt", command)))

        else:

            # Natural conversational reply

            speech = intent.get("speech") or ask_gemini(command)

            try:

                from engine.memory import log_message

                log_message("user", command)

                log_message("priya", speech)

            except Exception:

                pass

            speak(speech)





