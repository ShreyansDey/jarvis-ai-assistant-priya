"""
Windows System Media Controls and Direct YouTube Playback.
Uses native Windows virtual-key codes (ctypes) with extended-key flags,
WM_APPCOMMAND shell broadcasting, and browser window targeting to control
Spotify, YouTube, VLC, and browser audio sessions.
"""
import re
import time
import ctypes
from ctypes import wintypes
import urllib.parse
import webbrowser
import requests
from libraries.musiclibrary import music

# Windows Virtual-Key Codes & App Commands
VK_SPACE = 0x20
VK_KEY_K = 0x4B
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_STOP = 0xB2
VK_MEDIA_PLAY_PAUSE = 0xB3  # Windows official VK_MEDIA_PLAY_PAUSE (179)

WM_APPCOMMAND = 0x0319
APPCOMMAND_MEDIA_NEXTTRACK = 11
APPCOMMAND_MEDIA_PREVIOUSTRACK = 12
APPCOMMAND_MEDIA_STOP = 13
APPCOMMAND_MEDIA_PLAY_PAUSE = 14

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002

user32 = ctypes.windll.user32


def _send_media_key(vk_code: int):
    """Sends a global virtual keydown and keyup event with the required extended-key flag and scan=0."""
    user32.keybd_event(vk_code, 0, KEYEVENTF_EXTENDEDKEY, 0)
    user32.keybd_event(vk_code, 0, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)


def _set_browser_audio_mute(mute: bool):
    """Mutes or unmutes browser audio sessions (Edge, Chrome, Brave) using pycaw."""
    try:
        from pycaw.pycaw import AudioUtilities
        sessions = AudioUtilities.GetAllSessions()
        for s in sessions:
            if s.Process and s.Process.name().lower() in ["msedge.exe", "chrome.exe", "brave.exe", "firefox.exe"]:
                s.SimpleAudioVolume.SetMute(1 if mute else 0, None)
    except Exception:
        pass


def _broadcast_app_command(cmd_id: int):
    """Broadcasts WM_APPCOMMAND to the active desktop session."""
    try:
        user32.SendMessageTimeoutW(
            0xFFFF,  # HWND_BROADCAST
            WM_APPCOMMAND,
            0,
            (cmd_id << 16),
            2,  # SMTO_ABORTIFHUNG
            200,  # 200ms timeout
            None,
        )
    except Exception:
        pass


def _find_media_browser_window():
    """Finds any active browser or media window containing YouTube or music."""
    found = []

    def enum_proc(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buff, length + 1)
                title = buff.value.lower()
                if "youtube" in title or "music.youtube" in title or "spotify" in title:
                    found.append(hwnd)
        return True

    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows(WNDENUMPROC(enum_proc), 0)
    return found[0] if found else None


def _toggle_youtube() -> bool:
    """Directly triggers YouTube play/pause shortcut 'k' if a YouTube window is open."""
    yt_hwnd = _find_media_browser_window()
    if not yt_hwnd:
        return False
    try:
        prev_fg = user32.GetForegroundWindow()
        try:
            user32.AllowSetForegroundWindow(-1)
        except Exception:
            pass
        user32.SetForegroundWindow(yt_hwnd)
        time.sleep(0.12)  # Give Windows adequate time to switch foreground focus

        # Send 'k' (YouTube's universal play/pause shortcut)
        k_scan = user32.MapVirtualKeyW(VK_KEY_K, 0)
        user32.keybd_event(VK_KEY_K, k_scan, 0, 0)
        user32.keybd_event(VK_KEY_K, k_scan, KEYEVENTF_KEYUP, 0)
        time.sleep(0.08)

        if prev_fg and prev_fg != yt_hwnd:
            user32.SetForegroundWindow(prev_fg)
        return True
    except Exception:
        return False


def play_pause_media() -> None:
    """Toggles play/pause: targets YouTube tab if open, otherwise uses global media key."""
    # Unmute browser audio if it was previously muted
    _set_browser_audio_mute(False)

    # 1. If YouTube window is found, toggle it directly with 'k'
    if _toggle_youtube():
        return

    # 2. Hardware media key with scan=0 (native Windows SMTC for Edge/Chrome/Spotify)
    _send_media_key(VK_MEDIA_PLAY_PAUSE)
    _broadcast_app_command(APPCOMMAND_MEDIA_PLAY_PAUSE)


def _youtube_next_video() -> bool:
    """Sends YouTube's native 'Shift + N' shortcut to advance video in-place without opening tabs."""
    yt_hwnd = _find_media_browser_window()
    if not yt_hwnd:
        return False
    try:
        prev_fg = user32.GetForegroundWindow()
        try:
            user32.AllowSetForegroundWindow(-1)
        except Exception:
            pass
        user32.SetForegroundWindow(yt_hwnd)
        time.sleep(0.12)

        # Shift (0x10) + N (0x4E)
        user32.keybd_event(0x10, 0, 0, 0)
        n_scan = user32.MapVirtualKeyW(0x4E, 0)
        user32.keybd_event(0x4E, n_scan, 0, 0)
        user32.keybd_event(0x4E, n_scan, KEYEVENTF_KEYUP, 0)
        user32.keybd_event(0x10, 0, KEYEVENTF_KEYUP, 0)
        time.sleep(0.08)

        if prev_fg and prev_fg != yt_hwnd:
            user32.SetForegroundWindow(prev_fg)
        return True
    except Exception:
        return False


def _youtube_prev_video() -> bool:
    """Sends YouTube's native 'Shift + P' shortcut to go back to previous video in-place."""
    yt_hwnd = _find_media_browser_window()
    if not yt_hwnd:
        return False
    try:
        prev_fg = user32.GetForegroundWindow()
        try:
            user32.AllowSetForegroundWindow(-1)
        except Exception:
            pass
        user32.SetForegroundWindow(yt_hwnd)
        time.sleep(0.12)

        # Shift (0x10) + P (0x50)
        user32.keybd_event(0x10, 0, 0, 0)
        p_scan = user32.MapVirtualKeyW(0x50, 0)
        user32.keybd_event(0x50, p_scan, 0, 0)
        user32.keybd_event(0x50, p_scan, KEYEVENTF_KEYUP, 0)
        user32.keybd_event(0x10, 0, KEYEVENTF_KEYUP, 0)
        time.sleep(0.08)

        if prev_fg and prev_fg != yt_hwnd:
            user32.SetForegroundWindow(prev_fg)
        return True
    except Exception:
        return False


def next_track() -> None:
    """Skips to the next track on YouTube (in-place) or desktop media players."""
    # 1. If YouTube is active, skip in-place via Shift+N (avoids opening new tabs)
    if _youtube_next_video():
        return

    # 2. Desktop media players
    _send_media_key(VK_MEDIA_NEXT_TRACK)
    _broadcast_app_command(APPCOMMAND_MEDIA_NEXTTRACK)


def previous_track() -> None:
    """Jumps back to the previous track or restarts the current song."""
    if _youtube_prev_video():
        return
    _send_media_key(VK_MEDIA_PREV_TRACK)
    _broadcast_app_command(APPCOMMAND_MEDIA_PREVIOUSTRACK)


def stop_media() -> None:
    """Stops or pauses active media playback across Spotify, YouTube, and media players."""
    # 1. Try to toggle YouTube video off
    toggled = _toggle_youtube()

    # 2. Global media stop
    _send_media_key(VK_MEDIA_STOP)
    _broadcast_app_command(APPCOMMAND_MEDIA_STOP)
    if not toggled:
        _send_media_key(VK_MEDIA_PLAY_PAUSE)

    # 3. Direct pycaw silence fallback to guarantee audio stops
    _set_browser_audio_mute(True)


def play_youtube_direct(query: str) -> str:
    """
    Plays a song directly:
    1. Checks if the query matches a nickname in musiclibrary.py.
    2. Otherwise, scrapes the top video ID from YouTube search and opens
       https://www.youtube.com/watch?v=<id> directly so playback starts automatically.
    """
    clean_query = query.strip().lower()
    clean_query = re.sub(r"^(?:play\s+(?:song\s+)?|song\s+)", "", clean_query).strip()

    if not clean_query:
        return "What song would you like me to play?"

    # Terminate any previously playing video/audio first so they don't overlap!
    stop_media()
    time.sleep(0.08)
    _set_browser_audio_mute(False)

    # 1. Check local catalog in musiclibrary.py
    for name, url in music.items():
        if name in clean_query or clean_query in name:
            webbrowser.open(url)
            return f"Playing {name.title()} from your library."

    # 2. Query YouTube search and extract top video ID directly
    encoded = urllib.parse.quote(clean_query)
    search_url = f"https://www.youtube.com/results?search_query={encoded}"

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
    }

    try:
        res = requests.get(search_url, headers=headers, timeout=5)
        if res.status_code == 200:
            video_ids = re.findall(r"watch\?v=([a-zA-Z0-9_-]{11})", res.text)
            if video_ids:
                first_video_id = video_ids[0]
                direct_url = f"https://www.youtube.com/watch?v={first_video_id}"
                webbrowser.open(direct_url)
                return f"Playing {clean_query} for you."
    except Exception:
        pass

    # Fallback to search results page
    webbrowser.open(search_url)
    return f"Opening {clean_query} on YouTube."
