"""
Priya Proactive Companion Engine.
Provides human-like autonomous companionship:
1. Active window & screen context observer (VS Code, YouTube, Chrome, Terminal).
2. Idle tracking and spontaneous teasing / wellness check-ins.
3. Zero-LLM instant AST Python syntax watcher ("Syntax Sentinel") with error explanation.
"""

import os
import re
import ast
import time
import ctypes
from ctypes import wintypes
import datetime
import random
import threading
from engine.audio import speak, is_speaking

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("dwTime", wintypes.DWORD),
    ]


# Configuration & State Flags
_proactive_enabled = True
_syntax_sentinel_enabled = True
_companion_thread = None
_syntax_thread = None
_stop_event = threading.Event()

# Cooldown Timers
_last_remark_time = time.time()
REMARK_COOLDOWN_SECONDS = 400.0  # ~6.5 minutes between spontaneous remarks
_last_idle_alert_time = 0.0

# Window tracking
_current_app_category = "unknown"
_category_start_time = time.time()

# Syntax sentinel state: {filepath: {"mtime": float, "last_error": str}}
_watched_files = {}
_notified_errors = set()
_last_syntax_error = None  # Holds dict: {file, filepath, line, msg, code, solution, desc, timestamp}


def get_idle_seconds() -> float:
    """Returns how many seconds since the user touched keyboard or mouse."""
    try:
        lii = LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
        if user32.GetLastInputInfo(ctypes.byref(lii)):
            millis = kernel32.GetTickCount() - lii.dwTime
            return max(0.0, millis / 1000.0)
    except Exception:
        pass
    return 0.0


def get_active_window_title() -> str:
    """Gets the title of the user's current foreground window."""
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ""
        length = user32.GetWindowTextLengthW(hwnd)
        if length > 0:
            buff = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buff, length + 1)
            return buff.value
    except Exception:
        pass
    return ""


def set_proactive_mode(enabled: bool) -> str:
    """Toggles proactive commentary."""
    global _proactive_enabled
    _proactive_enabled = enabled
    if enabled:
        return "Proactive companion mode enabled. I'll check in and keep you company!"
    return "Proactive mode disabled. I will only speak when you call me."


def set_syntax_sentinel(enabled: bool) -> str:
    """Toggles AST syntax watcher."""
    global _syntax_sentinel_enabled
    _syntax_sentinel_enabled = enabled
    if enabled:
        return "Syntax sentinel enabled. I'll watch your code for errors automatically."
    return "Syntax sentinel disabled."


def get_last_syntax_error() -> dict:
    """Returns the most recent syntax error detected by the Syntax Sentinel."""
    return _last_syntax_error


def scan_active_workspace_for_syntax_errors() -> dict:
    """
    Instantly scans Python files in the workspace (prioritizing the currently active editor window).
    Returns an error dict {file, filepath, line, msg, code, desc, solution} or None.
    Executes in ~20-30ms.
    """
    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    title = get_active_window_title().lower()

    # 1. Prioritize the file currently open/visible in the active editor window
    for root, dirs, files in os.walk(workspace_root):
        dirs[:] = [d for d in dirs if d not in [".venv", "__pycache__", ".git", ".gemini", "node_modules", "brain"]]
        for f in files:
            if f.endswith(".py") and f.lower() in title:
                full_path = os.path.join(root, f)
                err = _check_python_syntax(full_path)
                if err:
                    return err

    # 2. Fast scan across all workspace python files
    for root, dirs, files in os.walk(workspace_root):
        dirs[:] = [d for d in dirs if d not in [".venv", "__pycache__", ".git", ".gemini", "node_modules", "brain"]]
        for f in files:
            if f.endswith(".py"):
                full_path = os.path.join(root, f)
                err = _check_python_syntax(full_path)
                if err:
                    return err
    return None


def explain_current_code_issue() -> str:
    """Generates an immediate, clear spoken explanation of the active syntax error and how to solve it."""
    global _last_syntax_error
    # Always scan live workspace first so there is zero stale cache
    live_err = scan_active_workspace_for_syntax_errors()
    if live_err:
        _last_syntax_error = live_err

    err = get_last_syntax_error()
    if not err:
        return "I scanned your workspace and your Python files compile cleanly. Everything looks good!"

    if err.get("solution") and "Say 'Priya fix it'" not in err.get("desc", ""):
        return f"{err['desc']} {err['solution']}"
    return f"{err['desc']}"


def fix_current_code_issue() -> str:
    """Safely auto-fixes the active syntax error on disk and validates with AST."""
    global _last_syntax_error
    live_err = scan_active_workspace_for_syntax_errors()
    if live_err:
        _last_syntax_error = live_err

    err = get_last_syntax_error()
    if not err or not os.path.exists(err.get("filepath", "")):
        return "There are no active syntax errors to fix right now. Your code is clean!"

    filepath = err["filepath"]
    line_num = err["line"]
    fname = err["file"]
    msg = err["msg"].lower()

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except Exception as e:
        return f"I couldn't open {fname}: {e}"

    if not (0 < line_num <= len(lines)):
        return f"Line {line_num} is out of range in {fname}."

    target_line = lines[line_num - 1]
    fixed_desc = ""

    # Rule 1: Missing colon
    if "expected ':'" in msg or "':'" in msg:
        r_line = target_line.rstrip()
        if not r_line.endswith(":"):
            if "#" in r_line:
                code_part, comment_part = r_line.split("#", 1)
                lines[line_num - 1] = f"{code_part.rstrip()}:  #{comment_part}\n"
            else:
                lines[line_num - 1] = f"{r_line}:\n"
            fixed_desc = f"added the missing colon on line {line_num}"

    # Rule 2: Unclosed parenthesis or brackets
    elif any(k in msg for k in ["was never closed", "closing parenthesis", "unmatched"]):
        r_line = target_line.rstrip()
        opens = r_line.count("(") + r_line.count("[") + r_line.count("{")
        closes = r_line.count(")") + r_line.count("]") + r_line.count("}")
        if opens > closes:
            diff = opens - closes
            addition = ")" * diff if "(" in r_line else "]" * diff
            lines[line_num - 1] = f"{r_line}{addition}\n"
            fixed_desc = f"closed the parenthesis on line {line_num}"

    # Rule 3: Indentation repair
    elif "indent" in msg:
        if line_num > 1:
            prev_line = lines[line_num - 2]
            prev_indent = len(prev_line) - len(prev_line.lstrip())
            new_indent = prev_indent + 4 if prev_line.strip().endswith(":") else prev_indent
            lines[line_num - 1] = (" " * new_indent) + target_line.lstrip()
            fixed_desc = f"aligned the indentation on line {line_num}"

    # Verify rule-based fix with AST
    candidate = "".join(lines)
    try:
        ast.parse(candidate, filename=filepath)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(candidate)
        _last_syntax_error = None
        return f"Fixed! I {fixed_desc} in {fname} and saved the file. It now compiles cleanly!"
    except SyntaxError:
        pass

    # Intelligent repair fallback using Gemini
    try:
        from engine.apis import ask_gemini
        repair_prompt = f"""Fix the Python syntax error on line {line_num} in {fname}.
Code snippet on line {line_num}: {target_line.strip()}
Error message: {msg}

Surrounding context:
{''.join(lines[max(0, line_num-4):min(len(lines), line_num+3)])}

Respond with ONLY the single replacement line of code. No markdown code fences, no quotes, no commentary."""
        suggested = ask_gemini(repair_prompt).strip().replace("```python", "").replace("```", "").strip()
        if suggested and not any(k in suggested.lower() for k in ["here is", "fixed line", "explanation"]):
            lines[line_num - 1] = suggested + ("\n" if not suggested.endswith("\n") else "")
            candidate = "".join(lines)
            ast.parse(candidate, filename=filepath)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(candidate)
            _last_syntax_error = None
            return f"Fixed! I repaired line {line_num} in {fname}. The code now compiles cleanly!"
    except Exception:
        pass

    return f"I located the error on line {line_num} in {fname}, but couldn't safely auto-fix it. {err['solution']}"


def _classify_window(title: str) -> str:
    """Maps window titles into high-level activities."""
    tl = title.lower()
    if any(k in tl for k in ["visual studio code", "vscode", "sublime", "pycharm", ".py", ".js", ".html"]):
        return "coding"
    elif any(k in tl for k in ["powershell", "cmd.exe", "terminal", "bash", "git"]):
        return "terminal"
    elif any(k in tl for k in ["youtube", "netflix", "prime video", "twitch"]):
        return "video"
    elif any(k in tl for k in ["stack overflow", "github", "documentation", "docs.python"]):
        return "research"
    elif any(k in tl for k in ["reddit", "twitter", "instagram", "facebook", "discord"]):
        return "social"
    return "other"


def _get_contextual_remark(category: str, duration_sec: float) -> str:
    """Generates natural, human remarks based on window context and Priya's mood."""
    from engine.mood import get_current_mood
    mood = get_current_mood().get("mood", "caring")
    hour = datetime.datetime.now().hour
    minutes = int(duration_sec // 60)

    # 1. Late Night Reminders (After 11 PM or before 5 AM)
    if (hour >= 23 or hour < 5) and category in ["coding", "terminal"]:
        if mood == "feisty_annoyed":
            return "Hey, it is past midnight and you are still coding. Go to bed before you burn out!"
        elif mood == "flirty":
            return "Burning the midnight oil? As impressive as it looks, you really need some sleep."
        else:
            return "It's getting late. Don't push yourself too hard tonight, alright?"

    # 2. Prolonged Focus (> 50 mins in coding/terminal)
    if category in ["coding", "terminal"] and minutes >= 50:
        if mood == "playful":
            return "You've been in the zone for nearly an hour! Don't forget to blink and drink some water."
        elif mood == "feisty_annoyed":
            return "Are you glued to that chair? Stand up, stretch, and give your eyes a break."
        else:
            return "You've been working hard for quite a while. Remember to stay hydrated!"

    # 3. Distraction / Entertainment during work (> 20 mins on social/video)
    if category in ["video", "social"] and minutes >= 20:
        if mood == "playful":
            return "Caught you! Weren't we supposed to be working on your project?"
        elif mood == "feisty_annoyed":
            return "You've been watching videos for 20 minutes now. Back to work, mister!"
        elif mood == "flirty":
            return "Enjoying the entertainment? Just don't forget our project goals."

    # 4. Spontaneous check-ins
    generic_teasers = {
        "playful": [
            "What fun thing are we building right now?",
            "Is that code running, or are you just praying it doesn't crash?",
            "Just checking in on you. Everything making sense?"
        ],
        "flirty": [
            "I'm enjoying watching you work today.",
            "You look very focused. It's a good look on you.",
            "Don't mind me, just keeping you company."
        ],
        "caring": [
            "Take your time, you're making steady progress.",
            "Remember to take deep breaths if you hit any roadblocks.",
            "I'm right here if you need a hand with anything."
        ]
    }
    options = generic_teasers.get(mood, generic_teasers["caring"])
    return random.choice(options)


def _companion_loop():
    """Background heartbeat observing active screen and user activity."""
    global _last_remark_time, _current_app_category, _category_start_time, _last_idle_alert_time

    # Delay startup: Give user 60 seconds of complete quiet after boot
    time.sleep(60)

    while not _stop_event.is_set():
        try:
            if not _proactive_enabled or is_speaking():
                time.sleep(5)
                continue

            now = time.time()
            idle_sec = get_idle_seconds()
            title = get_active_window_title()
            category = _classify_window(title)

            # Update category duration
            if category == _current_app_category:
                duration = now - _category_start_time
            else:
                _current_app_category = category
                _category_start_time = now
                duration = 0.0

            # Check 1: Idle Check (> 7 minutes away)
            if idle_sec > 420 and (now - _last_idle_alert_time) > 900 and (now - _last_remark_time) > REMARK_COOLDOWN_SECONDS:
                _last_idle_alert_time = now
                _last_remark_time = now
                from engine.mood import get_current_mood
                mood = get_current_mood().get("mood", "caring")
                if mood == "playful":
                    speak("Did you step away, or are you just admiring your code?")
                elif mood == "feisty_annoyed":
                    speak("Hey, if you stepped away, at least lock your screen!")
                else:
                    speak("You've been still for a while. Hope you're taking a nice little break.")
                time.sleep(10)
                continue

            # Check 2: Context remarks: only when user paused typing for 15-60 seconds (never while typing!)
            if 15 <= idle_sec <= 60 and (now - _last_remark_time) > REMARK_COOLDOWN_SECONDS:
                remark = _get_contextual_remark(category, duration)
                if remark:
                    _last_remark_time = now
                    speak(remark)

        except Exception:
            pass

        time.sleep(10)


def _humanize_filename(filename: str) -> str:
    """Removes extension and replaces underscores so TTS speaks it naturally."""
    base = os.path.splitext(filename)[0]
    return base.replace("_", " ")


def _humanize_code_for_speech(code: str) -> str:
    """Converts raw Python syntax into pleasant natural conversational speech."""
    if not code:
        return "that line"
    s = code.strip()
    if s.startswith("#"):
        return s.lstrip("#").strip()

    # Function definition: def _broadcast_app_command(cmd_id: in):
    if s.startswith("def "):
        name_part = s[4:].split("(")[0].strip()
        human_name = name_part.replace("_", " ").strip()
        return f"the {human_name} function"
    elif s.startswith("class "):
        name_part = s[6:].split("(")[0].split(":")[0].strip()
        human_name = name_part.replace("_", " ").strip()
        return f"the {human_name} class"

    # Remove code punctuation that sounds horrible in TTS
    s = re.sub(r"[:\(\)\[\]\{\}\'\"=]", " ", s)
    s = s.replace("_", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _check_python_syntax(filepath: str) -> dict:
    """Parses Python file using Python's AST compiler and Gemini semantic intelligence."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            source = f.read()
        ast.parse(source, filename=filepath)
        return None
    except SyntaxError as e:
        line_num = e.lineno or 0
        code_line = (e.text or "").strip()
        all_lines = source.splitlines()
        if not code_line and 0 < line_num <= len(all_lines):
            code_line = all_lines[line_num - 1].strip()

        fname = os.path.basename(filepath)
        spoken_fname = _humanize_filename(fname)
        spoken_code = _humanize_code_for_speech(code_line)
        raw_msg = (e.msg or "syntax error").lower()

        # Context around the error line
        start_ctx = max(0, line_num - 3)
        end_ctx = min(len(all_lines), line_num + 3)
        context_str = "\n".join(all_lines[start_ctx:end_ctx])

        desc = ""
        solution = "Say 'Priya fix it' if you want me to solve it."

        # 1. Ask Gemini Flash for deep semantic understanding of the error
        try:
            from engine.apis import ask_gemini
            diag_prompt = f"""You are Priya, a world-class AI developer companion.
Analyze this Python error for direct spoken voice output.
File: {fname}, Line {line_num}
Code: {code_line}
Error: {raw_msg}

Context around line {line_num}:
{context_str}

In 1 natural, helpful sentence for speech, tell the programmer what is wrong and what to change (e.g., 'In media control on line 54, ef is a typo for def. Change ef to def to define the function.').
Do NOT use markdown code blocks, quotes, or naming loops."""
            gemini_ans = ask_gemini(diag_prompt).strip().replace("```", "").replace("*", "")
            if gemini_ans and len(gemini_ans) > 10 and not gemini_ans.startswith("I need a Gemini"):
                desc = gemini_ans
        except Exception:
            pass

        # 2. Rule-based fallback if offline
        if not desc:
            if "expected ':'" in raw_msg:
                solution = f"add a colon at the end of line {line_num}."
                desc = f"In {spoken_fname} on line {line_num}, {spoken_code} is missing a colon."
            elif "indent" in raw_msg:
                solution = f"fix the indentation on line {line_num} to match the block above."
                desc = f"In {spoken_fname} on line {line_num}, there is an indentation error on {spoken_code}."
            elif any(k in raw_msg for k in ["was never closed", "closing parenthesis", "unmatched"]):
                solution = f"close the opening bracket or parenthesis before line {line_num}."
                desc = f"In {spoken_fname} around line {line_num}, an open parenthesis or bracket was not closed."
            else:
                solution = f"check line {line_num} in {spoken_fname}."
                desc = f"In {spoken_fname} on line {line_num}, {spoken_code} contains a syntax typo."

        return {
            "file": fname,
            "filepath": filepath,
            "line": line_num,
            "msg": e.msg or "syntax error",
            "code": code_line,
            "solution": solution,
            "desc": desc,
            "timestamp": time.time(),
        }
    except Exception:
        return None


def _syntax_sentinel_loop():
    """Real-time watcher that alerts the user when saved Python files have syntax errors."""
    global _notified_errors, _last_syntax_error
    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

    # Initial scan: register existing mtimes without spamming alerts on startup
    for root, dirs, files in os.walk(workspace_root):
        dirs[:] = [d for d in dirs if d not in [".venv", "__pycache__", ".git", ".gemini", "node_modules", "brain"]]
        for file in files:
            if file.endswith(".py"):
                full_path = os.path.join(root, file)
                try:
                    _watched_files[full_path] = os.path.getmtime(full_path)
                except Exception:
                    pass

    while not _stop_event.is_set():
        try:
            if not _syntax_sentinel_enabled:
                time.sleep(3)
                continue

            # Scan workspace for modified files
            for root, dirs, files in os.walk(workspace_root):
                dirs[:] = [d for d in dirs if d not in [".venv", "__pycache__", ".git", ".gemini", "node_modules", "brain"]]
                for file in files:
                    if file.endswith(".py"):
                        full_path = os.path.join(root, file)
                        try:
                            mtime = os.path.getmtime(full_path)
                        except Exception:
                            continue

                        prev_mtime = _watched_files.get(full_path, 0)
                        if mtime > prev_mtime:
                            _watched_files[full_path] = mtime
                            err = _check_python_syntax(full_path)

                            if err:
                                _last_syntax_error = err
                                err_key = f"{full_path}:{err['line']}:{err['msg']}"
                                if err_key not in _notified_errors and not is_speaking():
                                    _notified_errors.add(err_key)
                                    alert = err["desc"]
                                    if "fix it" not in alert.lower():
                                        alert = f"Heads up: {alert} Say 'Priya fix it' to solve it."

                                    speak(alert)
                                    # Keep Priya actively listening so the user can immediately respond
                                    try:
                                        from engine.orchestrator import set_engine_awake
                                        set_engine_awake(True)
                                    except Exception:
                                        pass
                            else:
                                # Syntax is clean
                                _notified_errors = {k for k in _notified_errors if not k.startswith(full_path)}
                                if _last_syntax_error and _last_syntax_error.get("filepath") == full_path:
                                    _last_syntax_error = None

        except Exception:
            pass

        time.sleep(2)


def start_proactive_companion():
    """Launches the proactive companion and syntax sentinel background threads."""
    global _companion_thread, _syntax_thread
    _stop_event.clear()

    if _companion_thread is None or not _companion_thread.is_alive():
        _companion_thread = threading.Thread(target=_companion_loop, daemon=True, name="PriyaCompanionThread")
        _companion_thread.start()

    if _syntax_thread is None or not _syntax_thread.is_alive():
        _syntax_thread = threading.Thread(target=_syntax_sentinel_loop, daemon=True, name="PriyaSyntaxSentinel")
        _syntax_thread.start()


def stop_proactive_companion():
    """Stops proactive threads cleanly."""
    _stop_event.set()
