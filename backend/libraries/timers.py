"""
Voice-Activated Timers & Reminders
Schedules non-blocking countdown timers and reminders with spoken + Web HUD alerts.
"""

import re
import time
import uuid
import threading
from typing import Dict

_timers_lock = threading.Lock()
_active_timers: Dict[str, dict] = {}


def parse_duration_seconds(text: str) -> int:
    """Extracts total duration in seconds from natural phrases like '1 hour 25 mins 10 sec'."""
    t = (text or "").lower()
    total = 0
    for val, unit in re.findall(r"(\d+)\s*(hours?|hrs?|hr|minutes?|mins?|min|seconds?|secs?|sec)", t):
        n = int(val)
        if unit.startswith("h"):
            total += n * 3600
        elif unit.startswith("m"):
            total += n * 60
        else:
            total += n
    if total == 0 and "pomodoro" in t:
        total = 25 * 60
    return total


def _format_duration(seconds: int) -> str:
    if seconds >= 3600:
        h, rem = divmod(seconds, 3600)
        m = rem // 60
        return f"{h} hour{'s' if h != 1 else ''}" + (f" and {m} minutes" if m else "")
    if seconds >= 60:
        m, s = divmod(seconds, 60)
        return f"{m} minute{'s' if m != 1 else ''}" + (f" and {s} seconds" if s else "")
    return f"{seconds} second{'s' if seconds != 1 else ''}"


def set_timer_or_reminder(query: str) -> str:
    """Parses duration and label, schedules a daemon timer, and speaks on completion."""
    seconds = parse_duration_seconds(query)
    if seconds <= 0:
        return "Please tell me how long to set the timer for, Boss (for example, '10 minutes' or '30 seconds')."

    # Extract reminder label if present
    label_match = re.search(r"\bto\s+(.+)$", query or "", re.IGNORECASE)
    if label_match:
        label = label_match.group(1).strip()
    elif "pomodoro" in (query or "").lower():
        label = "Pomodoro focus session"
    else:
        label = "Timer"

    timer_id = uuid.uuid4().hex[:6]
    ends_at = time.time() + seconds

    def _on_fire():
        with _timers_lock:
            _active_timers.pop(timer_id, None)
        try:
            from engine.audio import speak
            if label.lower() == "timer":
                speak("Time is up, Boss! Your timer has finished.")
            else:
                speak(f"Reminder, Boss: {label}!")
        except Exception:
            pass

    t = threading.Timer(seconds, _on_fire)
    t.daemon = True
    with _timers_lock:
        _active_timers[timer_id] = {"label": label, "ends_at": ends_at, "timer": t}
    t.start()

    human_dur = _format_duration(seconds)
    if label.lower() == "timer":
        return f"Timer set for {human_dur}, Boss."
    return f"Got it, Boss. I'll remind you to {label} in {human_dur}."


def list_active_timers() -> str:
    """Lists all currently running timers and remaining durations."""
    now = time.time()
    with _timers_lock:
        items = list(_active_timers.values())
    if not items:
        return "You have no active timers or reminders right now, Boss."
    parts = []
    for item in items:
        rem = max(1, int(item["ends_at"] - now))
        parts.append(f"{item['label']} ({_format_duration(rem)} left)")
    return f"Active timers: {', '.join(parts)}."


def cancel_all_timers() -> str:
    """Cancels all active timers and reminders."""
    with _timers_lock:
        count = len(_active_timers)
        for item in _active_timers.values():
            try:
                item["timer"].cancel()
            except Exception:
                pass
        _active_timers.clear()
    if count == 0:
        return "There were no active timers to cancel, Boss."
    return f"Cancelled {count} active timer{'s' if count != 1 else ''}, Boss."
