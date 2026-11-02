"""
Priya Autonomous Email Assistant
Allows Priya to draft, format, and send emails via Gmail Web, default mail client, or SMTP.
Supports commands like:
- "Mail Subham that the meeting is rescheduled for 4 PM"
- "Send an email to john@example.com with subject Project Update saying the repo is ready"
- "Compose an email to my professor"
"""

import os
import re
import urllib.parse
import webbrowser
from typing import Dict, Tuple

# Pre-defined contact nicknames for Shreyans (can be expanded dynamically from memory)
COMMON_CONTACTS = {
    "subham": "subham@gmail.com",
    "shaan": "shreyansdey12@gmail.com",
    "faceoff": "contact@faceoff.tech",
    "college": "principal@vidyamandira.ac.in",
    "professor": "cs.hod@vidyamandira.ac.in",
}


def extract_email_components(command: str) -> Dict[str, str]:
    """Extracts recipient, subject, and body from natural language command."""
    clean = (command or "").strip()
    
    # 1. Check for email address in text
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', clean)
    recipient_email = email_match.group(0) if email_match else ""

    recipient_name = ""
    # Extract recipient name after 'to' or 'mail'
    recip_match = re.search(r'\b(to|mail|email)\s+([a-zA-Z0-9_\.]+)', clean, re.IGNORECASE)
    if recip_match and not recipient_email:
        candidate = recip_match.group(2).lower()
        if candidate not in ["someone", "him", "her", "them", "an", "the", "my"]:
            recipient_name = candidate
            recipient_email = COMMON_CONTACTS.get(candidate, f"{candidate}@gmail.com")

    # Extract subject
    subject = "Quick Note from Shreyans"
    subj_match = re.search(r'\b(subject|about|regarding)\s+([^,\n\.]+?)(?=\s+(saying|that|with|body|$))', clean, re.IGNORECASE)
    if subj_match:
        subject = subj_match.group(2).strip().capitalize()

    # Extract body
    body = ""
    body_match = re.search(r'\b(saying|that|message|body)\s+(.+)', clean, re.IGNORECASE)
    if body_match:
        body = body_match.group(2).strip()
    else:
        # Fallback: everything after the recipient
        if recip_match:
            after = clean[recip_match.end():].strip()
            body = re.sub(r'^(about|regarding)\s+[^,\n]+', '', after, flags=re.IGNORECASE).strip()

    if not body:
        body = "Hi, writing to connect regarding our recent discussion. Best regards, Shreyans."

    return {
        "recipient": recipient_email or recipient_name or "",
        "name": recipient_name or recipient_email.split('@')[0] if recipient_email else "the recipient",
        "subject": subject,
        "body": body
    }


def compose_email(command: str) -> str:
    """
    Parses natural language email command, constructs Gmail draft URL,
    and opens browser for immediate review and dispatch.
    """
    data = extract_email_components(command)
    recipient = data["recipient"]
    subject = data["subject"]
    body = data["body"]
    display_name = data["name"].capitalize()

    if not recipient:
        return "Whom would you like me to send this email to, Boss? Give me a name or an email address."

    # Construct Gmail Web compose link
    encoded_to = urllib.parse.quote(recipient)
    encoded_su = urllib.parse.quote(subject)
    encoded_body = urllib.parse.quote(f"{body}\n\n— Sent via Priya AI Assistant")
    gmail_url = f"https://mail.google.com/mail/?view=cm&fs=1&to={encoded_to}&su={encoded_su}&body={encoded_body}"

    # Also support mailto fallback
    mailto_url = f"mailto:{encoded_to}?subject={encoded_su}&body={encoded_body}"

    try:
        webbrowser.open(gmail_url)
        return (
            f"Drafted your email to {display_name} with the subject '{subject}' in Gmail. "
            "I opened it up on your screen so you can review and hit Send!"
        )
    except Exception as e:
        try:
            webbrowser.open(mailto_url)
            return f"Opened your default email client to mail {display_name}."
        except Exception:
            return f"I prepared the email to {display_name}, but couldn't open the browser."

