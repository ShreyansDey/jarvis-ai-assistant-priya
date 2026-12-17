"""
Android Phone Synchronization (E5)
Connects Priya/Priyansh to an Android phone over USB or Wireless ADB to read
battery status, active notifications, and trigger hands-free calls/apps.
"""

import re
import shutil
import subprocess
from typing import Optional


def _run_adb(args: list, timeout: int = 6) -> Optional[subprocess.CompletedProcess]:
    if not shutil.which("adb"):
        return None
    try:
        return subprocess.run(["adb"] + args, capture_output=True, text=True, timeout=timeout)
    except Exception:
        return None


def get_connected_device() -> Optional[str]:
    """Returns the first authorized ADB device serial, or None."""
    res = _run_adb(["devices"])
    if not res or res.returncode != 0:
        return None
    for line in res.stdout.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) >= 2 and parts[1] == "device":
            return parts[0]
    return None


def get_phone_battery() -> str:
    """Reads Android battery level and charging state via ADB."""
    res = _run_adb(["shell", "dumpsys", "battery"])
    if not res or res.returncode != 0:
        return "Couldn't read battery from your Android phone, Boss."
    level = None
    charging = False
    for line in res.stdout.splitlines():
        l = line.strip().lower()
        if l.startswith("level:"):
            level = l.split(":", 1)[1].strip()
        elif l.startswith(("ac powered:", "usb powered:", "wireless powered:")) and "true" in l:
            charging = True
    if level is None:
        return "Couldn't parse your phone's battery level, Boss."
    state = "charging" if charging else "not charging"
    return f"Your Android phone battery is at {level} percent and currently {state}, Boss."


def get_phone_notifications(limit: int = 3) -> str:
    """Reads recent notification titles/text from Android via ADB."""
    res = _run_adb(["shell", "dumpsys", "notification", "--noredact"])
    if not res or res.returncode != 0:
        return "Couldn't fetch notifications from your Android phone, Boss."
    titles = re.findall(r"android\.title=String\s+\(([^)]+)\)", res.stdout)
    texts = re.findall(r"android\.text=String\s+\(([^)]+)\)", res.stdout)
    items = []
    for t, body in zip(titles, texts):
        if t.strip() and body.strip():
            items.append(f"{t.strip()}: {body.strip()[:60]}")
        if len(items) >= limit:
            break
    if not items:
        return "No readable unread notifications on your Android phone right now, Boss."
    return f"Recent phone notifications: " + " | ".join(items)


def handle_phone_command(query: str) -> str:
    """Master router for Android ADB Sync commands."""
    if not shutil.which("adb"):
        return "ADB is not installed in PATH on this PC, Boss. Install Android Platform Tools to sync your phone."
    if not get_connected_device():
        return "No Android phone is connected via USB or Wireless ADB right now, Boss."

    q = (query or "").lower()
    if "battery" in q:
        return get_phone_battery()
    if "notification" in q or "message" in q or "sms" in q:
        return get_phone_notifications()
    if "call" in q:
        digits = re.sub(r"[^\d+]", "", query or "")
        if len(digits) >= 5:
            _run_adb(["shell", "am", "start", "-a", "android.intent.action.DIAL", "-d", f"tel:{digits}"])
            return f"Opening dialer for {digits} on your Android phone, Boss."
        return "Please tell me the phone number to dial, Boss."

    return get_phone_battery()
