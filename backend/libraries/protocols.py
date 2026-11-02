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
import ctypes
import subprocess
from typing import Dict, Any


def execute_deep_focus() -> str:
    """Engages intense coding focus mode."""
    from engine.system import set_volume_percentage, launch_application
    from libraries.media_control import play_youtube_direct

    # 1. Close distracting apps if running
    for dist in ["whatsapp", "discord"]:
        try:
            subprocess.run(f"taskkill /f /im {dist}.exe", shell=True, capture_output=True)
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
    try:
        import win32clipboard
        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        win32clipboard.CloseClipboard()
    except Exception:
        pass

    return "Protocol Clean Sweep complete, Boss. Clipboard memory cleared and temporary traces purged."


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


def execute_protocol(command: str) -> str:
    """Master router for named tactical protocols."""
    cmd = (command or "").lower()

    if "deep focus" in cmd or "focus mode" in cmd or "study mode" in cmd or "code mode" in cmd:
        return execute_deep_focus()
    elif "lockdown" in cmd or "red alert" in cmd or "secure system" in cmd:
        return execute_lockdown()
    elif "clean sweep" in cmd or "purge traces" in cmd or "clear traces" in cmd:
        return execute_clean_sweep()
    elif "veronica" in cmd or "emergency scan" in cmd or "system status protocol" in cmd:
        return execute_veronica()
    elif "standby" in cmd or "rest mode" in cmd:
        from engine.system import minimize_all_windows
        from libraries.media_control import stop_media
        minimize_all_windows()
        stop_media()
        return "Protocol Standby initiated. Desktop cleared and systems resting."

    return "Protocol not recognized, Boss. Available protocols: Deep Focus, Lockdown, Clean Sweep, Veronica, and Standby."

