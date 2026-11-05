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
import psutil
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

def _is_whatsapp_window(w, mod) -> bool:
    """Verifies that an accessibility element is an authentic WhatsApp desktop or web window."""
    try:
        name = (w.CurrentName or "").strip().lower()
        if re.search(r'(?:\([0-9]+\)\s*)?whatsapp', name):
            return True
        pid = w.CurrentProcessId
        try:
            p = psutil.Process(pid)
            p_name = p.name().lower()
            if "whatsapp" in p_name:
                return True
        except Exception:
            pass
        return False
    except Exception:
        return False


def _attach_to_desktop():
    """Ensures background and worker threads are securely attached to the interactive user desktop."""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        hwinsta = user32.OpenWindowStationW("WinSta0", False, 0x037F)
        if hwinsta:
            user32.SetProcessWindowStation(hwinsta)
            hdesk = user32.OpenDesktopW("Default", 0, False, 0x01FF)
            if hdesk:
                user32.SetThreadDesktop(hdesk)
                return hdesk
    except Exception:
        pass
    return None


def _get_uia_interface():
    """Lazily creates and returns the Windows UIAutomation COM interface."""
    try:
        _attach_to_desktop()
        import comtypes.client
        mod = comtypes.client.GetModule("UIAutomationCore.dll")
        return comtypes.client.CreateObject(mod.CUIAutomation), mod
    except Exception:
        return None, None


def _clean_message_gist(sender: str, text: str) -> str:
    """Uses fast sentence boundaries to summarize long messages cleanly without blocking on network."""
    if not text or text == "Chat open":
        return "Chat open"

    clean_t = text.strip()
    if len(clean_t) <= 65 and "\n" not in clean_t:
        return clean_t

    # Fast offline normalization: extract first sentence up to 75 characters
    first_thought = re.split(r'[.!?\n]+', clean_t)[0].strip()
    if len(first_thought) > 75:
        first_thought = first_thought[:72].rsplit(' ', 1)[0] + "..."
    return first_thought or clean_t[:75]


def _parse_whatsapp_item(raw_name: str) -> Optional[dict]:
    """Parses a WhatsApp conversation item label with accurate contact, sender, time, and recency weight."""
    if not raw_name:
        return None
    name = raw_name.strip()
    if name.startswith(("•", "*", "-", "#", "[", "`", ">", "|")):
        return None

    is_pinned = bool(re.search(r'\bpinned(?:\s+chat)?\b', name, flags=re.IGNORECASE))
    clean = re.sub(r'\b(pinned\s+chat|pinned|muted)\b', '', name, flags=re.IGNORECASE).strip()

    unread_match = re.search(r'(\d+)\s+unread(?:\s+messages?)?', clean, flags=re.IGNORECASE)
    is_unread = bool(unread_match)
    clean = re.sub(r'\d+\s+unread(?:\s+messages?)?', '', clean, flags=re.IGNORECASE).strip()

    # 1. Match explicit group notification format: "Group from Sender at Time: Message"
    group_match = re.search(
        r'^(.*?)\s+from\s+(.*?)\s+at\s+(\d{1,2}:\d{2}(?:\s*[AaPp][Mm])?|[Yy]esterday|[Tt]oday|[A-Za-z]+day|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?):\s*(.*)$',
        clean,
        flags=re.IGNORECASE
    )
    if group_match:
        contact = group_match.group(1).strip(" |,:-")
        sender = group_match.group(2).strip(" |,:-")
        time_str = group_match.group(3).strip()
        raw_preview = group_match.group(4).strip()
        t_low = time_str.lower()
        if re.search(r'\d{1,2}:\d{2}', t_low):
            h_m = re.findall(r'\d+', t_low)
            hh = int(h_m[0]) if len(h_m) > 0 else 0
            mm = int(h_m[1]) if len(h_m) > 1 else 0
            if "pm" in t_low and hh < 12:
                hh += 12
            elif "am" in t_low and hh == 12:
                hh = 0
            timestamp_weight = 100000 + (hh * 60 + mm)
        elif "today" in t_low:
            timestamp_weight = 90000
        elif "yesterday" in t_low:
            timestamp_weight = 50000
        else:
            timestamp_weight = 20000
        preview = _clean_message_gist(sender, raw_preview)
    else:
        # 2. Match standard list item format with timestamp
        time_match = re.search(r'\b(\d{1,2}:\d{2}(?:\s*[AaPp][Mm])?|[Yy]esterday|[Tt]oday|[Mm]onday|[Tt]uesday|[Ww]ednesday|[Tt]hursday|[Ff]riday|[Ss]aturday|[Ss]unday|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)\b', clean)

        time_str = "Recent"
        timestamp_weight = 0

        if time_match:
            time_str = time_match.group(1).strip()
            before_time = clean[:time_match.start()].strip(" |,:-")
            after_time = clean[time_match.end():].strip(" |,:-")

            t_low = time_str.lower()
            if re.search(r'\d{1,2}:\d{2}', t_low):
                h_m = re.findall(r'\d+', t_low)
                hh = int(h_m[0]) if len(h_m) > 0 else 0
                mm = int(h_m[1]) if len(h_m) > 1 else 0
                if "pm" in t_low and hh < 12:
                    hh += 12
                elif "am" in t_low and hh == 12:
                    hh = 0
                timestamp_weight = 100000 + (hh * 60 + mm)
            elif "today" in t_low:
                timestamp_weight = 90000
            elif "yesterday" in t_low:
                timestamp_weight = 50000
            elif any(d in t_low for d in ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]):
                timestamp_weight = 20000
            else:
                timestamp_weight = 5000

            if after_time:
                contact = before_time.strip(" |,:-")
                msg_body = after_time.strip(" |,:-")
            else:
                if ":" in before_time:
                    c_p, m_p = before_time.split(":", 1)
                    contact = c_p.strip(" |,:-")
                    msg_body = m_p.strip(" |,:-")
                elif "|" in before_time:
                    c_parts = [p.strip(" |,:-") for p in before_time.split("|") if p.strip(" |,:-")]
                    contact = c_parts[0] if c_parts else before_time
                    msg_body = " | ".join(c_parts[1:])
                elif "," in before_time:
                    c_parts = [p.strip(" |,:-") for p in before_time.split(",") if p.strip(" |,:-")]
                    contact = c_parts[0] if c_parts else before_time
                    msg_body = ", ".join(c_parts[1:])
                else:
                    contact = before_time
                    msg_body = ""
            contact = contact.strip(" |,:-")
            sender = contact

            if ":" in msg_body:
                s_part, p_part = msg_body.split(":", 1)
                if len(s_part.strip()) <= 25 and not any(ch in s_part for ch in ["#", "\n", "*", "---", "http", "/", "\\", "{", "}", "[", "]"]):
                    sender = s_part.strip() or contact
                    raw_preview = p_part.strip()
                else:
                    sender = contact
                    raw_preview = msg_body.strip()
            else:
                sender = contact
                raw_preview = msg_body or "(Active conversation open)"

            preview = _clean_message_gist(sender, raw_preview) if raw_preview != "(Active conversation open)" else "(Active conversation open)"

        else:
            parts = [p.strip(" |,:-") for p in re.split(r'[,|\n]+', clean) if p.strip(" |,:-")]
            contact = parts[0] if parts else clean
            preview = _clean_message_gist(contact, parts[1]) if len(parts) > 1 else "(Active conversation open)"
            sender = contact
            timestamp_weight = 1000

    if not contact or any(k in contact.lower() for k in [
        "search", "filter", "chats", "status", "channels",
        "communities", "settings", "profile", "archived", "starred", "new chat", "camera"
    ]):
        return None

    is_outgoing = preview.lower().startswith("you:") or "you:" in preview.lower() or sender.lower() == "you"
    clean_prev = re.sub(r'^(you:\s*|\d+\s+unread\s+(message|messages)?\s*)', '', preview, flags=re.IGNORECASE).strip()

    return {
        "contact": contact,
        "sender": sender or contact,
        "preview": clean_prev or preview or "Chat open",
        "app": "WhatsApp",
        "time": time_str,
        "timestamp_weight": timestamp_weight,
        "is_pinned": is_pinned,
        "is_outgoing": is_outgoing,
        "is_unread": is_unread,
        "timestamp": time.time()
    }


def scan_whatsapp_desktop() -> List[Dict[str, str]]:
    """
    Scans WhatsApp Desktop and WhatsApp Web for recent and unread messages using Windows UIAutomation.
    Reads accessibility names / aria-labels from the conversation list across WinUI Desktop, WebView2, and PWA windows.
    STRICTLY NEVER focuses, clicks, or invokes items, guaranteeing NO blue ticks.
    """
    messages = []
    uia, mod = _get_uia_interface()
    if not uia or not mod:
        return messages

    try:
        import win32gui
        wa_hwnds = []

        def enum_wa_cb(hwnd, _):
            try:
                title = win32gui.GetWindowText(hwnd).strip()
                if "GDI+" in title or "Sink" in title:
                    return True
                if re.search(r'(?:\([0-9]+\)\s*)?whatsapp', title, re.IGNORECASE):
                    wa_hwnds.append(hwnd)
            except Exception:
                pass
            return True

        hdesk = _attach_to_desktop()
        for _ in range(5):
            try:
                if hdesk:
                    win32gui.EnumDesktopWindows(hdesk, enum_wa_cb, None)
                else:
                    win32gui.EnumWindows(enum_wa_cb, None)
                if wa_hwnds:
                    break
            except Exception:
                time.sleep(0.05)

        target_elements = []
        for hwnd in wa_hwnds:
            try:
                el = uia.ElementFromHandle(hwnd)
                if el:
                    target_elements.append(el)
            except Exception:
                pass

        # Fallback to root children if no HWNDs captured
        if not target_elements:
            try:
                root = uia.GetRootElement()
                true_cond = uia.CreateTrueCondition()
                all_wins = root.FindAll(mod.TreeScope_Children, true_cond)
                for i in range(all_wins.Length):
                    w = all_wins.GetElement(i)
                    if _is_whatsapp_window(w, mod):
                        target_elements.append(w)
            except Exception:
                pass

        if not target_elements:
            return messages

        cond_list_item = uia.CreatePropertyCondition(mod.UIA_ControlTypePropertyId, 50007)
        cond_data_item = uia.CreatePropertyCondition(mod.UIA_ControlTypePropertyId, 50029)
        cond_or = uia.CreateOrCondition(cond_list_item, cond_data_item)

        seen_contacts = set()
        for w in target_elements:
            try:
                items = w.FindAll(mod.TreeScope_Descendants, cond_or)
                for i in range(min(items.Length, 45)):
                    item = items.GetElement(i)
                    name = (item.CurrentName or "").strip()
                    if not name or len(name) < 4:
                        continue
                    parsed = _parse_whatsapp_item(name)
                    if not parsed or parsed.get("preview") == "Chat open":
                        # Try child text elements
                        try:
                            cond_text = uia.CreatePropertyCondition(mod.UIA_ControlTypePropertyId, 50020)
                            text_elems = item.FindAll(mod.TreeScope_Descendants, cond_text)
                            child_texts = [text_elems.GetElement(j).CurrentName.strip() for j in range(text_elems.Length) if text_elems.GetElement(j).CurrentName]
                            if len(child_texts) >= 2:
                                parsed = _parse_whatsapp_item(" | ".join(child_texts))
                        except Exception:
                            pass

                    if parsed:
                        contact_key = parsed["contact"].lower().strip()
                        if contact_key not in seen_contacts:
                            seen_contacts.add(contact_key)
                            messages.append(parsed)
            except Exception:
                continue
            if len(messages) >= 5:
                break

        # Sort messages by recency weight descending so latest time comes first
        messages.sort(key=lambda m: m.get("timestamp_weight", 0), reverse=True)

    except Exception as e:
        print(f"[GhostMode]: WhatsApp scan notice: {e}")

    return messages

def scan_telegram_desktop() -> List[Dict[str, str]]:
    """Scans Telegram Desktop for unread notifications and conversations."""
    messages = []
    try:
        import win32gui
        wins = []
        def enum_cb(hwnd, res):
            if win32gui.IsWindowVisible(hwnd):
                t = win32gui.GetWindowText(hwnd).strip()
                if t:
                    res.append((hwnd, t))
            return True
        win32gui.EnumWindows(enum_cb, wins)

        for hwnd, title in wins:
            if "telegram" in title.lower():
                tg_match = re.search(r'telegram\s*(?:\(([0-9]+)\))?', title, flags=re.IGNORECASE)
                if tg_match and tg_match.group(1):
                    count = tg_match.group(1)
                    messages.append({
                        "contact": "Telegram",
                        "sender": "Telegram Contact",
                        "preview": f"You have {count} unread Telegram message(s).",
                        "app": "Telegram",
                        "time": "Just now",
                        "is_outgoing": False,
                        "is_unread": True,
                        "timestamp": time.time(),
                        "timestamp_weight": 95000
                    })
                else:
                    messages.append({
                        "contact": "Telegram",
                        "sender": "Telegram",
                        "preview": "Telegram Desktop is active with no unread messages.",
                        "app": "Telegram",
                        "time": "Active",
                        "is_outgoing": False,
                        "is_unread": False,
                        "timestamp": time.time(),
                        "timestamp_weight": 1000
                    })
    except Exception:
        pass
    return messages


def scan_discord_desktop() -> List[Dict[str, str]]:
    """Scans Discord Desktop for unread mentions, notifications, and DMs."""
    messages = []
    try:
        import win32gui
        wins = []
        def enum_cb(hwnd, res):
            if win32gui.IsWindowVisible(hwnd):
                t = win32gui.GetWindowText(hwnd).strip()
                if t:
                    res.append((hwnd, t))
            return True
        win32gui.EnumWindows(enum_cb, wins)

        for hwnd, title in wins:
            if "discord" in title.lower():
                disc_match = re.search(r'\(([0-9•]+)\)\s*.*discord', title, flags=re.IGNORECASE)
                if disc_match:
                    cnt = disc_match.group(1)
                    messages.append({
                        "contact": "Discord",
                        "sender": "Discord User",
                        "preview": f"You have unread Discord notifications ({cnt}).",
                        "app": "Discord",
                        "time": "Just now",
                        "is_outgoing": False,
                        "is_unread": True,
                        "timestamp": time.time(),
                        "timestamp_weight": 95000
                    })
                else:
                    messages.append({
                        "contact": "Discord",
                        "sender": "Discord",
                        "preview": "Discord is active with no unread direct messages.",
                        "app": "Discord",
                        "time": "Active",
                        "is_outgoing": False,
                        "is_unread": False,
                        "timestamp": time.time(),
                        "timestamp_weight": 1000
                    })
    except Exception:
        pass
    return messages


def scan_browser_social_tabs() -> List[Dict[str, str]]:
    """Scans browser window titles AND background tabs for WhatsApp Web, Instagram Direct, and other tabs."""
    messages = []
    try:
        import win32gui

        wins = []
        def enum_cb(hwnd, res):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd).strip()
                if title:
                    res.append((hwnd, title))
            return True

        win32gui.EnumWindows(enum_cb, wins)
        tab_titles = [t for _, t in wins]

        # Inspect browser windows for background TabItem elements via UIAutomation
        uia, mod = _get_uia_interface()
        if uia and mod:
            try:
                root = uia.GetRootElement()
                true_cond = uia.CreateTrueCondition()
                top_wins = root.FindAll(mod.TreeScope_Children, true_cond)
                for i in range(min(top_wins.Length, 15)):
                    w = top_wins.GetElement(i)
                    try:
                        c_name = (w.CurrentClassName or "").lower()
                        if "chrome_widgetwin" in c_name or "applicationframe" in c_name:
                            cond_tab = uia.CreatePropertyCondition(mod.UIA_ControlTypePropertyId, 50019)
                            tabs = w.FindAll(mod.TreeScope_Descendants, cond_tab)
                            for j in range(min(tabs.Length, 30)):
                                tab_t = (tabs.GetElement(j).CurrentName or "").strip()
                                if tab_t and tab_t not in tab_titles:
                                    tab_titles.append(tab_t)
                    except Exception:
                        continue
            except Exception:
                pass

        for title in tab_titles:
            # 1. WhatsApp Web
            if "whatsapp" in title.lower():
                wa_match = re.search(r'\(([0-9]+)\)\s*whatsapp', title, flags=re.IGNORECASE)
                if wa_match:
                    count = wa_match.group(1)
                    messages.append({
                        "contact": "WhatsApp Web",
                        "sender": "WhatsApp Contact",
                        "preview": f"You have {count} unread WhatsApp conversation(s).",
                        "app": "WhatsApp",
                        "time": "Just now",
                        "is_outgoing": False,
                        "is_unread": True,
                        "timestamp": time.time(),
                        "timestamp_weight": 95000
                    })


            # 2. Instagram Direct & Web (Matches "Instagram", "Inbox • Chats", "Direct •")
            is_ig = any(k in title.lower() for k in ["instagram", "inbox • chats", "direct • instagram", "direct messages"])
            if is_ig:
                ig_unread = re.search(r'\(([0-9]+)\)', title)
                if ig_unread:
                    count = ig_unread.group(1)
                    messages.append({
                        "contact": "Instagram Direct",
                        "sender": "Instagram Contact",
                        "preview": f"You have {count} unread Instagram message(s).",
                        "app": "Instagram",
                        "time": "Just now",
                        "is_outgoing": False,
                        "is_unread": True,
                        "timestamp": time.time(),
                        "timestamp_weight": 95000
                    })
                else:
                    messages.append({
                        "contact": "Instagram Direct",
                        "sender": "Instagram",
                        "preview": "Instagram is active with no unread messages.",
                        "app": "Instagram",
                        "time": "Active",
                        "is_outgoing": False,
                        "is_unread": False,
                        "timestamp": time.time(),
                        "timestamp_weight": 1000
                    })
    except Exception:
        pass

    return messages


def get_all_ghost_messages() -> List[Dict[str, str]]:
    """Gathers all recent conversations across WhatsApp, Instagram, Telegram, and Discord."""
    results = []
    results.extend(scan_whatsapp_desktop())
    results.extend(scan_browser_social_tabs())
    results.extend(scan_telegram_desktop())
    results.extend(scan_discord_desktop())

    for m in _ghost_message_cache:
        if m not in results:
            results.append(m)

    # Sort all messages by timestamp_weight descending
    results.sort(key=lambda m: m.get("timestamp_weight", 0), reverse=True)
    return results


_last_ghost_scan = {
    "messages": [],
    "current_index": 0,
    "last_app": "WhatsApp",
    "timestamp": 0.0
}


def announce_ghost_messages(query: str = "") -> str:
    """
    Intelligently answers questions about incoming, outgoing, or recent messages across:
    WhatsApp, Instagram, Telegram, and Discord with explicit platform filtering,
    multi-message iteration for 'anymore' / 'next', and autonomous background app opening.
    """
    global _last_ghost_scan
    q = (query or "").lower().strip()

    # 0. Check if user is asking for the next message in an ongoing session ("anymore", "any other", "next message")
    is_follow_up = any(k in q for k in [
        "anymore", "any more", "any other", "next message", "next", "what else",
        "more message", "more messages", "other message", "other messages",
        "who else", "who else messaged", "anything else", "check next", "anymore and check"
    ])

    if is_follow_up and _last_ghost_scan["messages"] and (time.time() - _last_ghost_scan["timestamp"] < 300):
        _last_ghost_scan["current_index"] += 1
        idx = _last_ghost_scan["current_index"]
        msgs = _last_ghost_scan["messages"]
        app = _last_ghost_scan.get("last_app", "WhatsApp")

        if idx < len(msgs):
            target = msgs[idx]
            contact = target.get("contact") or "a contact"
            sender = target.get("sender") or contact
            preview = target.get("preview", "")
            time_str = target.get("time", "recently")
            is_out = target.get("is_outgoing", False)

            remaining = len(msgs) - (idx + 1)
            prompt_more = f" Say 'anymore' or 'next' to hear the next one." if remaining > 0 else ""

            if not preview or "(active conversation" in preview.lower() or "chat open" in preview.lower():
                return f"On {app}, your chat with {contact} was updated around {time_str}.{prompt_more}"
            elif is_out:
                return f"On {app}, your message to {contact} around {time_str} was: '{preview}'.{prompt_more}"
            elif sender and sender != contact and sender != "You":
                return f"On {app}, in {contact}, {sender} messaged at {time_str} saying: '{preview}'.{prompt_more}"
            else:
                return f"On {app}, {contact} messaged at {time_str} saying: '{preview}'.{prompt_more}"
        else:
            _last_ghost_scan["messages"] = []
            _last_ghost_scan["current_index"] = 0
            return f"That's all the recent messages on {app}, Boss! No more new or unread chats right now."

    # Detect if user asked for a specific platform
    target_app = None
    if any(k in q for k in ["instagram", "insta", "ig"]):
        target_app = "Instagram"
    elif any(k in q for k in ["whatsapp", "wa"]):
        target_app = "WhatsApp"
    elif any(k in q for k in ["telegram", "tg"]):
        target_app = "Telegram"
    elif any(k in q for k in ["discord"]):
        target_app = "Discord"

    all_raw = get_all_ghost_messages()

    # Filter to specific platform if user requested it
    if target_app:
        all_msgs = [m for m in all_raw if target_app.lower() in m.get("app", "").lower()]
    else:
        all_msgs = all_raw

    app_label = target_app or "social channels"

    # Jarvis-like Autonomous Launch: If target app isn't running, autonomously launch it instead of asking user!
    if target_app and not all_msgs:
        try:
            from engine.system import launch_application
            launch_application(target_app.lower())
            time.sleep(2.5)
            all_raw = get_all_ghost_messages()
            all_msgs = [m for m in all_raw if target_app.lower() in m.get("app", "").lower()]
        except Exception:
            pass

        # If desktop app is not installed or has no messages, try WhatsApp Web via browser
        if not all_msgs and "whatsapp" in target_app.lower():
            try:
                import webbrowser
                webbrowser.open("https://web.whatsapp.com")
                time.sleep(2.5)
                all_raw = get_all_ghost_messages()
                all_msgs = [m for m in all_raw if "whatsapp" in m.get("app", "").lower()]
            except Exception:
                pass

        if not all_msgs:
            set_suggested_app(target_app.lower())
            return (
                f"I launched {target_app} in the background for you, Boss! "
                f"It's initializing right now. Ask me again in just a few seconds to hear your new messages."
            )

    # 0. Check if user asked about a specific contact by name (e.g. "what did Shreyashree say", "check Sam")
    for m in all_raw:
        c_name = m.get("contact", "").lower()
        s_name = m.get("sender", "").lower()
        first_word = c_name.split()[0] if c_name else ""
        if (first_word and len(first_word) >= 3 and first_word in q) or (c_name and c_name in q) or (s_name and s_name in q):
            contact = m.get("contact", "your contact")
            sender = m.get("sender") or contact
            preview = m.get("preview", "")
            time_str = m.get("time", "recently")
            app = m.get("app", "WhatsApp")
            is_out = m.get("is_outgoing", False)
            if not preview or "(active conversation" in preview.lower() or "chat open" in preview.lower():
                return f"In your chat with {contact} on {app}, the conversation was updated around {time_str}. No new message text is visible in the chat list preview."
            elif is_out:
                return f"In your chat with {contact} on {app}, your last message around {time_str} was: '{preview}'."
            elif sender and sender != contact and sender != "You":
                return f"On {app}, in {contact}, {sender} messaged at {time_str} saying: '{preview}'."
            else:
                return f"On {app}, {contact} messaged at {time_str} saying: '{preview}'."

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
            app = target.get("app", "WhatsApp")
            return f"On {app}, you last messaged {contact} around {time_str}. You said: '{preview}'."
        elif all_msgs:
            top = all_msgs[0]
            contact = top.get("contact", "your latest chat")
            preview = top.get("preview", "")
            app = top.get("app", "WhatsApp")
            return f"On {app}, your latest active conversation was with {contact}. The last snippet shows: '{preview}'."
        else:
            set_suggested_app(target_app.lower() if target_app else "whatsapp")
            return f"I checked {app_label} in ghost mode, Boss. No active message threads were found."

    # 2. WHO MESSAGED ME LAST (Incoming)
    is_asking_last_received = any(k in q for k in [
        "who messaged me", "who messaged we", "who texted me", "who sent me", "who messaged last",
        "who texted last", "last message received", "latest message received", "last message", "latest message",
        "who wrote to me", "who pinged me", "who messaged", "who texted", "check message", "check messages",
        "unread message", "unread messages", "recent message", "recent messages", "what message", "what messages",
        "for instagram", "on instagram", "for insta", "on insta", "for telegram", "on telegram", "for whatsapp", "on whatsapp"
    ])

    if is_asking_last_received or target_app:
        incoming = [m for m in all_msgs if not m.get("is_outgoing")]
        if incoming:
            app = target_app or incoming[0].get("app", "WhatsApp")
            _last_ghost_scan["messages"] = incoming
            _last_ghost_scan["current_index"] = 0
            _last_ghost_scan["last_app"] = app
            _last_ghost_scan["timestamp"] = time.time()

            target = incoming[0]
            contact = target.get("contact") or "a contact"
            sender = target.get("sender") or contact
            preview = target.get("preview", "")
            time_str = target.get("time", "recently")

            other_count = len(incoming) - 1
            if other_count > 0:
                other_senders = list(dict.fromkeys([m.get("contact") for m in incoming[1:] if m.get("contact") and m.get("contact") != contact]))
                senders_str = ", ".join(other_senders[:2])
                more_hint = f" You also have {other_count} more recent message(s) from {senders_str}. Say 'anymore' or 'next' to hear them!"
            else:
                more_hint = ""

            if "active in your browser" in preview.lower() or "active with no unread" in preview.lower():
                return f"On {app}, {preview}"
            elif not preview or "(active conversation" in preview.lower() or "chat open" in preview.lower():
                return f"On {app}, your active conversation with {contact} was updated around {time_str}.{more_hint}"
            elif sender and sender != contact and sender != "You":
                return f"On {app}, in {contact}, {sender} messaged at {time_str} saying: '{preview}'.{more_hint}"
            else:
                return f"On {app}, {contact} messaged you last around {time_str}. They said: '{preview}'.{more_hint}"
        elif all_msgs:
            top = all_msgs[0]
            contact = top.get("contact", "your latest chat")
            preview = top.get("preview", "")
            app = top.get("app", target_app or "WhatsApp")
            return f"On {app}, your most recent message activity is from {contact}: '{preview}'."
        else:
            set_suggested_app(target_app.lower() if target_app else "whatsapp")
            return f"I checked {app_label} in ghost mode, Boss. No new or unread messages were detected."

    # 3. RECENT MESSAGES / SUMMARY
    if all_msgs:
        lines = []
        for m in all_msgs[:3]:
            c = m.get("contact", "Contact")
            s = m.get("sender", c)
            p = m.get("preview", "")
            t = m.get("time", "recently")
            a = m.get("app", "App")
            if s and s != c and s != "You":
                lines.append(f"{a} ({c} from {s} at {t}): '{p}'")
            else:
                lines.append(f"{a} ({c} at {t}): '{p}'")
        return f"Here is what I found in ghost mode across your channels: " + "; ".join(lines) + "."
    else:
        set_suggested_app(target_app.lower() if target_app else "whatsapp")
        return f"I checked {app_label} in ghost mode, Boss. You have no new or unread messages right now."
