"""
Priya Autonomous ChatGPT Bridge
Allows Priya to relay user inquiries to ChatGPT on screen while delivering
an instant 1-sentence spoken voice summary aloud.
"""

import re
import urllib.parse
import webbrowser


def ask_chatgpt(command: str) -> str:
    """
    Extracts the user's question, opens ChatGPT in the browser with the query pre-filled,
    and returns a concise spoken response.
    """
    clean = (command or "").strip()
    
    # Strip trigger words like 'ask chatgpt', 'tell chatgpt', 'chatgpt'
    prompt = re.sub(r'^(hey\s+priya\s+|priya\s+)?(please\s+)?(ask|tell|search\s+on|query|open)\s+(chatgpt|gpt)\s*(about|to|for|that|:|)?\s*', '', clean, flags=re.IGNORECASE).strip()

    if not prompt:
        prompt = "Hello! Help me write clean code."

    # Construct ChatGPT web URL with query parameter
    encoded_q = urllib.parse.quote(prompt)
    chatgpt_url = f"https://chatgpt.com/?q={encoded_q}"

    try:
        webbrowser.open(chatgpt_url)
    except Exception:
        pass

    # Provide quick spoken response via Gemini/Groq
    try:
        from engine.apis import ask_gemini
        quick_answer = ask_gemini(f"Give a punchy, smart 1-sentence spoken answer to: {prompt}")
        if quick_answer:
            return f"Opened ChatGPT on your screen with your question, Boss. In short: {quick_answer}"
    except Exception:
        pass

    return f"Opened ChatGPT with your question about '{prompt[:45]}' on screen, Boss!"
