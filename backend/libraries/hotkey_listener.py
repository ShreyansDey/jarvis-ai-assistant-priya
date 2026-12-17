"""
Global Hotkey Quick-Summon (Ctrl + Shift + Space)
Registers a system-wide Windows hotkey using native ctypes user32.RegisterHotKey
with zero external dependencies.
"""

import ctypes
from ctypes import wintypes
import threading

MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_NOREPEAT = 0x4000
VK_SPACE = 0x20
WM_HOTKEY = 0x0312
HOTKEY_ID = 1

_hotkey_started = False


def _on_hotkey_summon():
    print("\n[Hotkey]: Global summon (Ctrl+Shift+Space) triggered!", flush=True)
    try:
        from engine.audio import is_speaking, stop_speaking
        if is_speaking():
            stop_speaking()
    except Exception:
        pass
    try:
        from engine.orchestrator import set_engine_awake
        set_engine_awake(True)
    except Exception:
        pass


def start_hotkey_listener():
    """Starts a background daemon thread listening for Ctrl+Shift+Space."""
    global _hotkey_started
    if _hotkey_started:
        return
    _hotkey_started = True

    def _pump():
        user32 = ctypes.windll.user32
        if not user32.RegisterHotKey(None, HOTKEY_ID, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, VK_SPACE):
            return
        try:
            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                    _on_hotkey_summon()
        except Exception:
            pass
        finally:
            try:
                user32.UnregisterHotKey(None, HOTKEY_ID)
            except Exception:
                pass

    t = threading.Thread(target=_pump, daemon=True)
    t.start()
