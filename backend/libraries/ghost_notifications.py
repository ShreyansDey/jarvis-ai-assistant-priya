"""
Priya Confidential Ghost Mode Social Media & Message Reader.
Allows Priya to inspect incoming and outgoing WhatsApp, Instagram, and social messages
in 'Ghost / Ninja Mode' without triggering read receipts ("Seen" or blue ticks).
Answers:
- "Who did I message last?" (Outgoing)
- "Who messaged me last?" (Incoming)
- "Check recent messages / summary"
- "Any unread messages?"
"""

import os
import re
import sys
import time
import urllib.parse
from typing import List, Dict, Optional

# In-memory ghost message cache
_ghost_message_cache: List[Dict[str, str]] = []
_last_check_time = 0.0
_last_suggested_app: Optional[str] = None


def get_suggested_app() -> Optional[str]:
    global _last_suggested_app
    return _last_suggested_app


def set_suggested_app(app: Optional[str]):
    global _last_suggested_app
    _last_suggested_app = app

def _get_uia_interface():
    """Lazily creates and returns the Windows UIAutomation COM interface."""
    try:
        import comtypes.client
        mod = comtypes.client.GetModule("UIAutomationCore.dll")
        return comtypes.client.CreateObject(mod.CUIAutomation), mod
    except Exception:
        return None, None


def scan_whatsapp_desktop() -> List[Dict[str, str]]:
    """
    Scans WhatsApp Desktop for recent and unread messages using Windows UIAutomation.
    Reads accessibility names / aria-labels from the conversation list.
    STRICTLY NEVER focuses, clicks, or invokes items, guaranteeing NO blue ticks.
    """
    messages = []
    uia, mod = _get_uia_interface()
    if not uia or not mod:
        return messages

    try:
        root = uia.GetRootElement()
        cond_name = uia.CreatePropertyCondition(mod.UIA_NamePropertyId, "WhatsApp")
        whatsapp_win = root.FindFirst(mod.TreeScope_Children, cond_name)

        if not whatsapp_win:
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

        for i in range(min(items.Length, 20)):
            item = items.GetElement(i)
            try:
                name = (item.CurrentName or "").strip()
                if not name:
                    continue

                parts = [p.strip() for p in name.split(",") if p.strip()]
                if not parts:
                    continue

                contact = parts[0]
                # Filter out system controls or non-conversation items
                if any(k in contact.lower() for k in ["search", "filter", "chats", "status", "channels", "communities", "settings", "profile"]):
                    continue

                raw_snippet = parts[1] if len(parts) > 1 else ""
                time_str = parts[-1] if len(parts) > 2 else "Recent"
                is_unread = any("unread" in p.lower() for p in parts)
                is_outgoing = raw_snippet.lower().startswith("you:") or "you:" in raw_snippet.lower()

                clean_prev = re.sub(r'^(you:\s*|\d+\s+unread\s+(message|messages)?\s*)', '', raw_snippet, flags=re.IGNORECASE).strip()

                messages.append({
                    "contact": contact,
                    "sender": "You" if is_outgoing else contact,
                    "preview": clean_prev or raw_snippet or "Chat open",
                    "app": "WhatsApp",
                    "time": time_str,
                    "is_outgoing": is_outgoing,
                    "is_unread": is_unread,
                    "timestamp": time.time()
                })
            except Exception:
                continue

    except Exception as e:
        print(f"[GhostMode]: WhatsApp scan notice: {e}")

    return messages


def scan_browser_social_tabs() -> List[Dict[str, str]]:
    """Scans browser window titles for WhatsApp Web and Instagram Direct notifications."""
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
            # WhatsApp Web: e.g. "(1) WhatsApp" or "(3) WhatsApp - Google Chrome"
            wa_match = re.search(r'\(([0-9]+)\)\s*whatsapp', title, flags=re.IGNORECASE)
            if wa_match:
                count = wa_match.group(1)
                messages.append({
                    "contact": "WhatsApp Web",
                    "sender": "WhatsApp Contact",
                    "preview": f"You have {count} unread WhatsApp conversation(s).",
                    "app": "WhatsApp Web",
                    "time": "Just now",
                    "is_outgoing": False,
                    "is_unread": True,
                    "timestamp": time.time()
                })

            # Instagram Direct: e.g. "(2) Instagram" or "(1) Messages • Instagram"
            ig_match = re.search(r'\(([0-9]+)\)\s*(messages\s*•\s*)?instagram', title, flags=re.IGNORECASE)
            if ig_match:
                count = ig_match.group(1)
                messages.append({
                    "contact": "Instagram Direct",
                    "sender": "Instagram Contact",
                    "preview": f"You have {count} unread Instagram message(s).",
                    "app": "Instagram",
                    "time": "Just now",
                    "is_outgoing": False,
                    "is_unread": True,
                    "timestamp": time.time()
                })
    except Exception:
        pass

    return messages


def get_all_ghost_messages() -> List[Dict[str, str]]:
    """Gathers all recent conversations and unread alerts across WhatsApp and social apps."""
    results = []
    results.extend(scan_whatsapp_desktop())
    results.extend(scan_browser_social_tabs())

    for m in _ghost_message_cache:
        if m not in results:
            results.append(m)

    return results


def announce_ghost_messages(query: str = "") -> str:
    """
    Intelligently answers questions about incoming, outgoing, or recent messages:
    - "whom did I message last" / "who I messaged"
    - "who messaged me last"
    - "recent messages summary"
    - "any unread messages"
    """
    q = (query or "").lower().strip()
    all_msgs = get_all_ghost_messages()

    # 1. WHOM DID I MESSAGE LAST (Outgoing)
    is_asking_last_sent = any(k in q for k in [
        "whom i messaged", "who i messaged", "whom did i message", "who did i message",
        "whom i texted", "who i texted", "last person i messaged", "last person i texted",
        "whom did i text", "who did i text", "my last message", "last message i sent"
    ])

    if is_asking_last_sent:
        outgoing = [m for m in all_msgs if m.get("is_outgoing")]
        if outgoing:
            target = outgoing[0]
            contact = target.get("contact", "a contact")
            preview = target.get("preview", "")
            time_str = target.get("time", "recently")
            return f"You last messaged {contact} around {time_str}. You said: '{preview}'."
        elif all_msgs:
            # Fallback to the topmost conversation if is_outgoing flag was ambiguous
            top = all_msgs[0]
            contact = top.get("contact", "your latest chat")
            preview = top.get("preview", "")
            return f"Your latest active conversation was with {contact}. The last snippet shows: '{preview}'."
        else:
            set_suggested_app("whatsapp")
            return (
                "I checked your WhatsApp and social channels in ghost mode, Boss. "
                "WhatsApp isn't currently open on your screen so I can't read your active chat list. "
                "Say 'Open WhatsApp' if you'd like me to launch it for you!"
            )

    # 2. WHO MESSAGED ME LAST (Incoming)
    is_asking_last_received = any(k in q for k in [
        "who messaged me", "who texted me", "who sent me", "who messaged last",
        "who texted last", "last message received", "latest message received",
        "who wrote to me", "who Pinged me"
    ])

    if is_asking_last_received:
        incoming = [m for m in all_msgs if not m.get("is_outgoing")]
        if incoming:
            target = incoming[0]
            contact = target.get("contact") or target.get("sender", "a contact")
            preview = target.get("preview", "")
            time_str = target.get("time", "recently")
            app = target.get("app", "WhatsApp")
            return f"On {app}, {contact} messaged you last around {time_str}. They said: '{preview}'."
        elif all_msgs:
            top = all_msgs[0]
            contact = top.get("contact", "your latest chat")
            preview = top.get("preview", "")
            return f"Your most recent message activity is from {contact}: '{preview}'."
        else:
            set_suggested_app("whatsapp")
            return (
                "I checked your desktop in ghost mode, Boss. WhatsApp isn't currently open right now. "
                "You can say 'Open WhatsApp' and I'll launch it for you immediately!"
            )

    # 3. RECENT MESSAGES / SUMMARY
    is_asking_summary = any(k in q for k in [
        "recent message", "recent messages", "summarize message", "summarize messages",
        "summary of message", "summary of messages", "what are my messages",
        "check my chats", "recent chats", "what did they say", "what did they tell"
    ])

    if is_asking_summary:
        if all_msgs:
            lines = []
            for m in all_msgs[:3]:
                sender = m.get("sender") or m.get("contact", "Contact")
                prev = m.get("preview", "")
                app = m.get("app", "WhatsApp")
                lines.append(f"{sender} on {app} ('{prev}')")
            summary = "; ".join(lines)
            return f"Here is a quick summary of your recent conversations in ghost mode: {summary}. Your read receipts and blue ticks remain 100% untouched!"
        else:
            set_suggested_app("whatsapp")
            return (
                "No recent messages visible on your desktop right now, Boss. "
                "If WhatsApp is closed, just say 'Open WhatsApp' and I'll pull it up!"
            )

    # 4. DEFAULT: UNREAD MESSAGES / GENERAL CHECK
    unreads = [m for m in all_msgs if m.get("is_unread")]
    if unreads:
        parts = []
        for m in unreads[:3]:
            sender = m.get("contact") or m.get("sender", "Someone")
            prev = m.get("preview", "")
            app = m.get("app", "WhatsApp")
            parts.append(f"On {app}, {sender} sent: '{prev}'")
        summary = ". ".join(parts)
        return f"Boss, here are your unread messages in ghost mode: {summary}. Your chats were not opened, so blue ticks are untouched!"

    if all_msgs:
        top = all_msgs[0]
        contact = top.get("contact", "your latest chat")
        prev = top.get("preview", "")
        return f"You have no unread messages, Boss! Everything is caught up. Your last conversation was with {contact}: '{prev}'."

    return "Checked your messaging apps in ghost mode, Boss. You have no unread messages right now! Everything is quiet."
