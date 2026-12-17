"""
Windows System Clipboard Reader and Writer.
Uses native ctypes win32 APIs without requiring external pip dependencies.
"""
import ctypes
from ctypes import wintypes

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# Set accurate ctypes function signatures for 64-bit Windows safety
user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.OpenClipboard.restype = wintypes.BOOL
user32.CloseClipboard.argtypes = []
user32.CloseClipboard.restype = wintypes.BOOL
user32.EmptyClipboard.argtypes = []
user32.EmptyClipboard.restype = wintypes.BOOL
user32.GetClipboardData.argtypes = [wintypes.UINT]
user32.GetClipboardData.restype = wintypes.HANDLE
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
user32.SetClipboardData.restype = wintypes.HANDLE

kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalLock.restype = wintypes.LPVOID
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalUnlock.restype = wintypes.BOOL


def get_clipboard_text() -> str:
    """Reads whatever text or code is currently copied to the Windows clipboard."""
    if not user32.OpenClipboard(None):
        return ""

    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return ""

        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return ""

        try:
            return ctypes.c_wchar_p(ptr).value or ""
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def set_clipboard_text(text: str) -> bool:
    """Writes text back to the Windows clipboard."""
    if not text:
        return False

    if not user32.OpenClipboard(None):
        return False

    try:
        user32.EmptyClipboard()
        # Encode as null-terminated UTF-16 LE
        encoded = (text + "\0").encode("utf-16le")
        h_mem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(encoded))
        if not h_mem:
            return False

        ptr = kernel32.GlobalLock(h_mem)
        if not ptr:
            return False

        try:
            ctypes.memmove(ptr, encoded, len(encoded))
        finally:
            kernel32.GlobalUnlock(h_mem)

        user32.SetClipboardData(CF_UNICODETEXT, h_mem)
        return True
    finally:
        user32.CloseClipboard()



import re as _re
import time as _time
import threading as _threading
from collections import deque as _deque

_clipboard_history = _deque(maxlen=20)
_history_lock = _threading.Lock()
_watcher_started = False


def record_clipboard_item(text: str):
    """Records a non-empty clipboard snippet if different from the most recent entry."""
    clean = (text or "").strip()
    if not clean or len(clean) > 50000:
        return
    with _history_lock:
        if not _clipboard_history or _clipboard_history[0] != clean:
            _clipboard_history.appendleft(clean)


def start_clipboard_watcher():
    """Starts a lightweight background daemon polling clipboard changes every 1.5s."""
    global _watcher_started
    if _watcher_started:
        return
    _watcher_started = True

    def _loop():
        while True:
            try:
                txt = get_clipboard_text()
                if txt:
                    record_clipboard_item(txt)
            except Exception:
                pass
            _time.sleep(1.5)

    t = _threading.Thread(target=_loop, daemon=True)
    t.start()


def get_clipboard_history_summary(limit: int = 4) -> str:
    """Returns a concise spoken summary of recent clipboard items."""
    current = get_clipboard_text()
    if current:
        record_clipboard_item(current)
    with _history_lock:
        items = list(_clipboard_history)[:limit]
    if not items:
        return "Your clipboard history is currently empty, Boss."
    parts = []
    for idx, item in enumerate(items, 1):
        preview = " ".join(item.splitlines())
        if len(preview) > 55:
            preview = preview[:55] + "..."
        parts.append(f"Item {idx}: {preview}")
    return f"Here are your last {len(items)} copied items: " + " | ".join(parts)


def restore_clipboard_item(query_or_index: str) -> str:
    """Restores a previous clipboard entry by position (e.g. 'second last') or search keyword."""
    current = get_clipboard_text()
    if current:
        record_clipboard_item(current)

    q = (query_or_index or "").lower()
    with _history_lock:
        items = list(_clipboard_history)

    if not items:
        return "Your clipboard history is empty, Boss."

    chosen = None
    if any(k in q for k in ["second last", "2nd", "previous", "last one"]):
        idx = 1 if len(items) > 1 else 0
        chosen = items[idx]
    elif "third" in q or "3rd" in q:
        idx = 2 if len(items) > 2 else len(items) - 1
        chosen = items[idx]
    else:
        nums = _re.findall(r"\d+", q)
        if nums:
            idx = max(0, min(len(items) - 1, int(nums[0]) - 1))
            chosen = items[idx]
        else:
            search_term = _re.sub(
                r"^(?:search|find|restore|get)\s+(?:my\s+)?clipboard(?:\s+history)?(?:\s+for)?\s+",
                "",
                q,
            ).strip()
            for item in items:
                if search_term and search_term in item.lower():
                    chosen = item
                    break

    if not chosen:
        return "I couldn't find a matching item in your clipboard history, Boss."

    set_clipboard_text(chosen)
    preview = " ".join(chosen.splitlines())
    if len(preview) > 70:
        preview = preview[:70] + "..."
    return f"Restored to your clipboard, Boss: {preview}. Ready to paste."
