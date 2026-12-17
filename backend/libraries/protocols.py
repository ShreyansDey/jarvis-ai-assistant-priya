"""
Priya Tactical Protocols Engine — Inspired by Tony Stark's J.A.R.V.I.S.
Provides rapid, multi-system orchestration macros:
- Protocol Deep Focus (Closes distractions, opens VS Code, sets 30% volume, starts Lo-Fi beats)
- Protocol Lockdown (Instantly secures Windows workstation & mutes audio)
- Protocol Clean Sweep (Clears clipboard & purges temp scratch files)
- Protocol Veronica (Emergency high-load CPU/RAM audit & runaway process stabilizer)
- Protocol Standby (Minimizes all windows & pauses active media)
"""

import os
import sys
import time
import glob
import tempfile
import ctypes
import subprocess
from typing import Dict, Any, Optional

_pending_protocol: Optional[Dict[str, Any]] = None


def execute_deep_focus() -> str:
    """Engages intense coding focus mode."""
    from engine.system import set_volume_percentage, launch_application
    from libraries.media_control import play_youtube_direct

    # 1. Close distracting apps if running
    for dist in ["whatsapp", "discord"]:
        try:
            subprocess.run(["taskkill", "/f", "/im", f"{dist}.exe"], capture_output=True)
        except Exception:
            pass

    # 2. Launch VS Code
    launch_application("code")

    # 3. Adjust acoustic volume to optimal study level (30%)
    set_volume_percentage(30)

    # 4. Start background Lo-Fi stream
    try:
        play_youtube_direct("lofi hip hop radio beats to study to")
    except Exception:
        pass

    return "Protocol Deep Focus engaged, Boss. Distractions cleared, VS Code primed, and focus acoustics active. Let's lock in!"


def execute_lockdown() -> str:
    """Secures workstation instantly and mutes audio output."""
    from engine.system import toggle_mute, lock_workstation
    try:
        # Mute audio first
        ctypes.windll.user32.keybd_event(0xAD, 0, 0, 0)
        ctypes.windll.user32.keybd_event(0xAD, 0, 2, 0)
        # Lock workstation
        ctypes.windll.user32.LockWorkStation()
        return "Protocol Lockdown executed. Workstation secured."
    except Exception as e:
        return f"Lockdown error: {e}"


def execute_clean_sweep() -> str:
    """Clears clipboard memory and purges temporary voice & scratch files."""
    # 1. Clear Windows clipboard via built-in user32 (no pywin32 required)
    try:
        user32 = ctypes.windll.user32
        if user32.OpenClipboard(0):
            user32.EmptyClipboard()
            user32.CloseClipboard()
    except Exception:
        pass

    # 2. Purge temporary priya_*.mp3 audio files
    purged_count = 0
    try:
        temp_dir = tempfile.gettempdir()
        for f in glob.glob(os.path.join(temp_dir, "priya_*.mp3")):
            try:
                os.remove(f)
                purged_count += 1
            except OSError:
                pass
    except Exception:
        pass

    return f"Protocol Clean Sweep complete, Boss. Clipboard memory cleared and {purged_count} temporary audio traces purged."


def execute_veronica() -> str:
    """Tactical emergency system diagnostics & resource stabilization."""
    try:
        import psutil
        cpu = int(psutil.cpu_percent(interval=0.5))
        ram = int(psutil.virtual_memory().percent)
        
        # Check for rogue processes over 30% CPU
        rogue_procs = []
        for p in psutil.process_iter(['name', 'cpu_percent', 'memory_percent']):
            try:
                if p.info['cpu_percent'] and p.info['cpu_percent'] > 30.0 and p.info['name'] not in ['python.exe', 'code.exe']:
                    rogue_procs.append(p.info['name'])
            except Exception:
                continue

        status_str = f"Protocol Veronica active, Boss. CPU is at {cpu}%, RAM is at {ram}%."
        if rogue_procs:
            status_str += f" High-load processes detected: {', '.join(rogue_procs[:3])}."
        else:
            status_str += " All processing cores and memory sectors are running smoothly."

        return status_str
    except Exception as e:
        return f"Veronica diagnostics notice: {e}"


def authorize_pending_protocol() -> str:
    """D2: Stark Authorization Override — executes pending high-risk protocol if within 30s TTL."""
    global _pending_protocol
    if not _pending_protocol:
        return "No pending protocol requires authorization right now, Boss."
    if time.time() > _pending_protocol["expires_at"]:
        _pending_protocol = None
        return "Authorization window expired, Boss. Please re-issue the protocol command."

    proto_fn = _pending_protocol["fn"]
    _pending_protocol = None
    return proto_fn()


def execute_protocol(command: str, override: bool = False) -> str:
    """Master router for named tactical protocols with D1 Risk Advisory & D2 Stark Override."""
    global _pending_protocol
    cmd = (command or "").lower()

    if "deep focus" in cmd or "focus mode" in cmd or "study mode" in cmd or "code mode" in cmd:
        if not override:
            _pending_protocol = {"name": "Deep Focus", "fn": execute_deep_focus, "expires_at": time.time() + 30}
            return "Boss, Protocol Deep Focus will terminate WhatsApp and Discord, open VS Code, and lower volume. Say 'Override protocol' or 'I authorize it' to proceed."
        return execute_deep_focus()
    elif "lockdown" in cmd or "red alert" in cmd or "secure system" in cmd:
        if not override:
            _pending_protocol = {"name": "Lockdown", "fn": execute_lockdown, "expires_at": time.time() + 30}
            return "Boss, Protocol Lockdown will mute all audio and immediately lock your Windows workstation. Say 'Override protocol' or 'I authorize it' to proceed."
        return execute_lockdown()
    elif "clean sweep" in cmd or "purge traces" in cmd or "clear traces" in cmd:
        if not override:
            _pending_protocol = {"name": "Clean Sweep", "fn": execute_clean_sweep, "expires_at": time.time() + 30}
            return "Boss, Protocol Clean Sweep will wipe your clipboard and purge temporary audio files. Say 'Override protocol' or 'I authorize it' to proceed."
        return execute_clean_sweep()
    elif "veronica" in cmd or "emergency scan" in cmd or "system status protocol" in cmd:
        return execute_veronica()
    elif "code red" in cmd or "emergency dump" in cmd:
        from libraries.git_officer import execute_code_red
        return execute_code_red(override=override)
    elif "standby" in cmd or "rest mode" in cmd:
        from engine.system import minimize_all_windows
        from libraries.media_control import stop_media
        minimize_all_windows()
        stop_media()
        return "Protocol Standby initiated. Desktop cleared and systems resting."

    return "Protocol not recognized, Boss. Available protocols: Deep Focus, Lockdown, Clean Sweep, Veronica, and Standby."



def execute_routine(query: str) -> str:
    """Executes multi-step JARVIS routines (Morning, Coding, or Night)."""
    q = (query or "").lower()

    if "morning" in q:
        from engine.system import get_battery_status
        from libraries.network_sentinel import run_network_sentinel
        from libraries.git_officer import get_git_status

        parts = [
            "Good morning, Boss! Here is your system briefing.",
            get_battery_status(),
            run_network_sentinel("wifi"),
            get_git_status(),
        ]
        return " ".join(parts)

    if any(k in q for k in ["coding", "dev", "work"]):
        from engine.system import set_power_plan, emergency_memory_flush, launch_application
        from libraries.git_officer import get_git_status

        p1 = set_power_plan("performance")
        p2 = emergency_memory_flush()
        p3 = get_git_status()
        try:
            launch_application("code")
        except Exception:
            pass
        return f"Coding routine engaged, Boss. {p1} {p2} {p3} VS Code launched."

    if any(k in q for k in ["night", "bedtime", "sleep routine"]):
        from engine.system import set_power_plan
        p1 = set_power_plan("saver")
        p2 = execute_clean_sweep()
        return f"Night routine complete, Boss. {p1} {p2}"

    return "Available routines: Morning Routine, Coding Routine, and Night Routine, Boss."
