"""
Priya Confidential Ghost Mode Social Media & Message Reader.
Allows Priya to inspect incoming WhatsApp and Instagram messages in 'Ghost / Ninja Mode'
by extracting sender and preview details purely from accessibility nodes, window titles,
and OS preview buffers WITHOUT ever opening the conversation, focusing the window,
or triggering blue ticks / read receipts ("Seen").
"""

import os
import re
import sys
import time
from typing import List, Dict, Optional

# In-memory ghost message cache (Zero external disk persistence for 100% confidentiality)
_ghost_message_cache: List[Dict[str, str]] = []
_last_check_time = 0.0

def _get_uia_interface():
    """Lazily creates and returns the Windows UIAutomation COM interface."""
    try:
        import comtypes.client
        mod = comtypes.client.GetModule("UIAutomationCore.dll")
        return comtypes.client.CreateObject(mod.CUIAutomation), mod
    except Exception as e:
        return None, None


def scan_whatsapp_desktop() -> List[Dict[str, str]]:
    """
    Scans WhatsApp Desktop for unread messages using Windows UIAutomation.
    Reads ONLY accessibility names / aria-labels from the conversation list.
    STRICTLY NEVER focuses, clicks, or invokes any item, guaranteeing NO blue ticks.
    """
    messages = []
    uia, mod = _get_uia_interface()
    if not uia or not mod:
        return messages

    try:
        root = uia.GetRootElement()
        # Find WhatsApp window
        cond_name = uia.CreatePropertyCondition(mod.UIA_NamePropertyId, "WhatsApp")
        whatsapp_win = root.FindFirst(mod.TreeScope_Children, cond_name)

        if not whatsapp_win:
            # Try case-insensitive search across top-level windows
            true_cond = uia.CreateTrueCondition()
            all_wins = root.FindAll(mod.TreeScope_Children, true_cond)
            for i in range(all_wins.Length):
                w = all_wins.GetElement(i)
                try:
                    name = (w.CurrentName or "").lower()
                    if "whatsapp" in name:
                        whatsapp_win = w
                        break
                except Exception:
                    continue

        if not whatsapp_win:
            return messages

        # Find list items inside WhatsApp window (ControlTypeId 50007 = ListItem)
        cond_list_item = uia.CreatePropertyCondition(mod.UIA_ControlTypePropertyId, 50007)
        items = whatsapp_win.FindAll(mod.TreeScope_Descendants, cond_list_item)

        for i in range(min(items.Length, 30)):
            item = items.GetElement(i)
            try:
                name = item.CurrentName or ""
                # WhatsApp item accessibility string typically contains:
                # "Contact Name, Unread message count, Last message snippet, timestamp"
                if any(w in name.lower() for w in ["unread", "new message", "unread message"]):
                    # Parse out sender and snippet
                    parts = [p.strip() for p in name.split(",") if p.strip()]
                    sender = parts[0] if parts else "Unknown Contact"
                    preview = parts[2] if len(parts) > 2 else (parts[1] if len(parts) > 1 else "New message")
                    
                    # Clean up snippet
                    clean_prev = re.sub(r'^\d+\s+unread\s+(message|messages)?', '', preview, flags=re.IGNORECASE).strip()
                    messages.append({
                        "sender": sender,
                        "preview": clean_prev or preview,
                        "app": "WhatsApp",
                        "time": "Recent",
                        "timestamp": time.time()
                    })
            except Exception:
                continue

    except Exception as e:
        print(f"[GhostMode]: WhatsApp scan error: {e}")

    return messages


def scan_browser_social_tabs() -> List[Dict[str, str]]:
    """
    Scans browser windows (Chrome, Edge, Firefox, Brave) for WhatsApp Web
    and Instagram Direct unread tab notifications.
    Reads title prefixes like '(1) WhatsApp' or '(2) Instagram • Direct'.
    """
    messages = []
    try:
        import win32gui

        def enum_cb(hwnd, res):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd).strip()
                if title:
                    res.append((hwnd, title))
            return True

        wins = []
        win32gui.EnumWindows(enum_cb, wins)

        for hwnd, title in wins:
            title_lower = title.lower()

            # WhatsApp Web unread check: e.g. "(1) WhatsApp" or "(3) WhatsApp - Google Chrome"
            wa_match = re.search(r'\(([0-9]+)\)\s*whatsapp', title, flags=re.IGNORECASE)
            if wa_match:
                count = wa_match.group(1)
                messages.append({
                    "sender": "WhatsApp Contact",
                    "preview": f"You have {count} unread WhatsApp conversation(s).",
                    "app": "WhatsApp",
                    "time": "Just now",
                    "timestamp": time.time()
                })

            # Instagram Direct unread check: e.g. "(2) Instagram" or "(1) Messages • Instagram"
            ig_match = re.search(r'\(([0-9]+)\)\s*(messages\s*•\s*)?instagram', title, flags=re.IGNORECASE)
            if ig_match:
                count = ig_match.group(1)
                messages.append({
                    "sender": "Instagram",
                    "preview": f"You have {count} unread Instagram Direct message(s).",
                    "app": "Instagram",
                    "time": "Just now",
                    "timestamp": time.time()
                })

    except Exception as e:
        pass

    return messages


def get_all_ghost_messages() -> List[Dict[str, str]]:
    """Gathers all unread messages across WhatsApp Desktop, Web, and Instagram Direct."""
    global _ghost_message_cache
    results = []
    
    # 1. WhatsApp Desktop accessibility inspector
    results.extend(scan_whatsapp_desktop())
    
    # 2. Browser tab notifications
    results.extend(scan_browser_social_tabs())
    
    # 3. Include any simulated test notifications currently in memory
    for m in _ghost_message_cache:
        if m not in results:
            results.append(m)

    return results


def simulate_ghost_message(sender: str, preview: str, app: str = "WhatsApp") -> str:
    """Helper to stage a verified ghost-mode message in memory for testing."""
    global _ghost_message_cache
    entry = {
        "sender": sender,
        "preview": preview,
        "app": app,
        "time": "Just now",
        "timestamp": time.time()
    }
    _ghost_message_cache.append(entry)
    return f"Simulated {app} message from {sender} staged in Ghost Mode."


def clear_ghost_cache():
    """Wipes the confidential in-memory ghost cache."""
    global _ghost_message_cache
    _ghost_message_cache.clear()


def announce_ghost_messages(query: str = "") -> str:
    """
    Summarizes unread social media messages aloud in Ghost Mode.
    Reassures the user that read receipts (blue ticks / Seen) remain untouched.
    """
    q = (query or "").lower()
    all_msgs = get_all_ghost_messages()

    # Filter by specific app if requested
    if "whatsapp" in q:
        all_msgs = [m for m in all_msgs if m.get("app") == "WhatsApp"]
    elif any(k in q for k in ["instagram", "insta"]):
        all_msgs = [m for m in all_msgs if m.get("app") == "Instagram"]

    if not all_msgs:
        target = "WhatsApp or Instagram"
        if "whatsapp" in q:
            target = "WhatsApp"
        elif "instagram" in q or "insta" in q:
            target = "Instagram"
        return f"I checked your {target} in ghost mode, Boss. You have no unread messages right now! Everything is quiet."

    parts = []
    for m in all_msgs[:3]:
        sender = m.get("sender", "Someone")
        prev = m.get("preview", "")
        app = m.get("app", "Messages")
        parts.append(f"On {app}, {sender} sent: '{prev}'")

    summary = ". ".join(parts)
    return (
        f"Boss, here are your unread messages in ghost mode: {summary}. "
        f"I kept it 100% confidential—your chat wasn't opened, so your blue tick or seen receipt is completely untouched!"
    )

