"""
Proactive Activity & Focus Timeline (Screenpipe-lite)
Tracks active foreground window titles in-memory (zero screenshots, zero keystrokes)
to summarize session focus and per-app time.
"""

import time
import ctypes
import threading
from typing import Dict

_activity_lock = threading.Lock()
_app_seconds: Dict[str, int] = {}
_tracker_started = False


def _get_active_window_name() -> str:
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ""
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return ""
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = (buf.value or "").strip()
        if not title:
            return ""
        lower = title.lower()
        for app_key, label in [
            ("visual studio code", "VS Code"),
            ("antigravity", "Antigravity"),
            ("google chrome", "Chrome"),
            ("microsoft edge", "Edge"),
            ("powershell", "Terminal"),
            ("command prompt", "Terminal"),
            ("windows terminal", "Terminal"),
            ("whatsapp", "WhatsApp"),
            ("discord", "Discord"),
            ("spotify", "Spotify"),
        ]:
            if app_key in lower:
                return label
        return title.split(" - ")[-1][:32]
    except Exception:
        return ""


def record_activity_sample(app_name: str = None, seconds: int = 10):
    """Records an activity sample for an app."""
    name = (app_name or _get_active_window_name() or "").strip()
    if not name:
        return
    with _activity_lock:
        _app_seconds[name] = _app_seconds.get(name, 0) + seconds


def start_activity_tracker():
    """Starts a lightweight 10-second foreground-window daemon tracker."""
    global _tracker_started
    if _tracker_started:
        return
    _tracker_started = True

    def _loop():
        while True:
            try:
                record_activity_sample(seconds=10)
            except Exception:
                pass
            time.sleep(10)

    t = threading.Thread(target=_loop, daemon=True)
    t.start()


def _fmt_time(sec: int) -> str:
    if sec >= 60:
        m = round(sec / 60)
        return f"{m} minute{'s' if m != 1 else ''}"
    return f"{sec} seconds"


def get_activity_summary(query: str = "") -> str:
    """Returns a spoken summary of session focus across top active applications."""
    record_activity_sample(seconds=0)
    with _activity_lock:
        snapshot = sorted(_app_seconds.items(), key=lambda x: x[1], reverse=True)

    if not snapshot:
        return "I just started tracking your session focus, Boss. Check back in a minute!"

    q = (query or "").lower()
    for app, sec in snapshot:
        if app.lower() in q:
            return f"You have spent about {_fmt_time(sec)} in {app} this session, Boss."

    top_str = ", ".join(f"{app} ({_fmt_time(sec)})" for app, sec in snapshot[:4])
    return f"Here is your session focus breakdown, Boss: {top_str}."
