import os
import re
import json
import time
import requests
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
USER_NAME = os.getenv("USER_NAME", "Boss")

# Fast failover cache for Gemini rate limiting (HTTP 429)
_gemini_intent_429_until: float = 0.0


def call_ollama_llm(system_prompt: str, user_prompt: str, json_mode: bool = False) -> str | None:
    """Tier-3 Offline Local Edge Brain failover via local Ollama (localhost:11434)."""
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    model_name = os.getenv("OLLAMA_MODEL", "").strip()

    try:
        if not model_name:
            tags_res = requests.get(f"{base_url}/api/tags", timeout=1.5)
            if tags_res.status_code != 200:
                return None
            models = tags_res.json().get("models", [])
            if not models:
                return None
            model_name = models[0].get("name")
            if not model_name:
                return None

        print(f"[Multi-Provider]: Cloud LLMs unavailable. Failing over to Local Ollama ({model_name})...", flush=True)
        payload = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
        }
        if json_mode:
            payload["format"] = "json"

        res = requests.post(f"{base_url}/api/chat", json=payload, timeout=20)
        if res.status_code == 200:
            content = res.json().get("message", {}).get("content", "").strip()
            return content or None
    except Exception:
        return None
    return None


def call_groq_llm(system_prompt: str, user_prompt: str, json_mode: bool = False, max_tokens: int = 300) -> str | None:
    """Fallback LLM provider using Groq Cloud API (openai/gpt-oss-120b with qwen3.8-27b fallback).
    Provides ultra-fast (~500 tokens/sec) failover with zero cost."""
    if not GROQ_API_KEY:
        return None

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    # Models supported on Groq
    candidate_models = ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"]

    for model_name in candidate_models:
        payload = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.7,
            "max_tokens": max_tokens
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        try:
            res = requests.post(url, headers=headers, json=payload, timeout=10)
            if res.status_code == 200:
                data = res.json()
                return data["choices"][0]["message"]["content"].strip()
            if res.status_code == 400 and json_mode:
                payload.pop("response_format", None)
                retry_res = requests.post(url, headers=headers, json=payload, timeout=10)
                if retry_res.status_code == 200:
                    return retry_res.json()["choices"][0]["message"]["content"].strip()
            print(f"[Multi-Provider / Groq ({model_name})] HTTP {res.status_code}: {res.text}")
        except Exception as e:
            print(f"[Multi-Provider / Groq ({model_name})] Connection error: {e}")

    # Tier-3 Failover: Try local Ollama offline brain if cloud providers fail
    return call_ollama_llm(system_prompt, user_prompt, json_mode=json_mode)


from libraries.weather import get_weather
from libraries.dictionary import get_word_definition


def explain_clipboard_content(clipboard_text: str) -> str:
    """Uses Gemini to explain, diagnose, or summarize code, errors, or text on the clipboard."""
    text = (clipboard_text or "").strip()
    if not text:
        return "Your clipboard is currently empty. Copy some code, text, or an error message first!"

    if not GEMINI_API_KEY:
        preview = text[:80].replace('\n', ' ')
        return f"On your clipboard you have: {preview}."

    snippet = text[:1500]
    prompt = f"""You are Priya, a sharp and helpful desktop AI companion for {USER_NAME}.
He copied this text, code, or error to his Windows clipboard:
\"\"\"
{snippet}
\"\"\"

Task: Provide a natural 1 to 2 sentence spoken explanation.
- If it is an error, traceback, or exception: directly state the root cause and the simple fix.
- If it is code or data (JSON, SQL, function): explain what it does concisely.
- If it is general text: summarize the key point.

STRICT GUIDELINES:
1. Maximum 2 sentences. Keep it conversational for speech.
2. Do NOT use markdown, backticks, asterisks, bullet points, or emojis.
3. Speak directly without repeatedly saying his name."""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        res = requests.post(url, json=payload, timeout=10)
        if res.status_code == 200:
            return res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        else:
            print(f"[Multi-Provider]: Gemini clipboard explain error {res.status_code}. Trying Groq...")
            groq_res = call_groq_llm(prompt, "Explain the snippet.")
            if groq_res:
                return groq_res
    except Exception as e:
        print(f"[Multi-Provider]: Clipboard explain error: {e}. Trying Groq...")
        groq_res = call_groq_llm(prompt, "Explain the snippet.")
        if groq_res:
            return groq_res

    return "I had trouble analyzing your clipboard content right now."

def auto_extract_and_remember_facts(user_text: str):
    """Uses Gemini in the background to detect personal facts, preferences,
    habits, or project details mentioned by Boss, and saves them to PostgreSQL."""
    if not GEMINI_API_KEY:
        return

    # Skip trivial or very short commands
    if len(user_text.split()) < 3:
        return

    from engine.memory import remember_fact

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    prompt = f"""You are an episodic memory extractor for Priya AI Assistant.
{USER_NAME} said: "{user_text}"

Does this sentence reveal any personal fact, favorite thing, preference, habit, emotion, or project detail about {USER_NAME}?
If YES, return a JSON object conforming strictly to:
{{
  "has_fact": true,
  "category": "preference | fact | habit | project | emotion",
  "predicate": "short_snake_case_key (e.g. favorite_food, sleeps_at, prefers_framework, hobbies, favorite_music)",
  "object": "The exact value or preference (e.g. Biryani, 2 AM, React, Football, Lofi)"
}}
If NO personal fact is revealed (e.g. generic questions or commands like 'open chrome' or 'what is the weather'), return:
{{"has_fact": false}}"""

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }
    try:
        res = requests.post(url, json=payload, timeout=6)
        if res.status_code == 200:
            data = json.loads(res.json()["candidates"][0]["content"]["parts"][0]["text"])
            items = data if isinstance(data, list) else [data]
            for item in items:
                if item.get("has_fact"):
                    cat = item.get("category", "preference")
                    pred = item.get("predicate", "detail")
                    obj = item.get("object", "")
                    if pred and obj:
                        remember_fact(category=cat, predicate=pred, obj=obj, subject=USER_NAME)
                        print(f"🧠 [Memory Learned in PostgreSQL]: {pred} -> {obj}")
    except Exception:
        pass


def start_curious_conversation() -> str:
    """Generates a spontaneous, curious question to get to know {USER_NAME} better based on memory."""
    if not GEMINI_API_KEY:
        return "I'm right here! What's on your mind today?"

    from engine.memory import get_memory_context_string

    memory_context = get_memory_context_string()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"

    prompt = f"""You are Priya, a warm and curious AI companion for Boss.
{memory_context}

Ask Boss ONE natural, intriguing question to get to know him better.
Ask about his favorite food, what he enjoys outside coding, what music helps him focus, or his dream projects.
Keep it under 20 words, charming, warm, and natural for speech. Speak directly without overusing his name. No markdown or emojis."""

    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        res = requests.post(url, json=payload, timeout=8)
        if res.status_code == 200:
            return res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        pass

    return "I'd love to know more about you. What do you love doing most when you step away from your keyboard?"


def ask_gemini(prompt: str) -> str:
    """Sends a question to Google Gemini with memory context, curiosity, and emotional warmth."""
    if not GEMINI_API_KEY:
        return "I need a Gemini API key in my .env file to answer that question."

    from engine.memory import (
        get_memory_context_string,
        get_recent_conversation_history,
        log_message,
    )

    # 1. Background memory extraction
    try:
        import threading
        threading.Thread(target=auto_extract_and_remember_facts, args=(prompt,), daemon=True).start()
    except Exception:
        pass

    # 2. Retrieve episodic knowledge, recent dialogue turns, and emotional state
    memory_context = get_memory_context_string()
    recent_dialogue = get_recent_conversation_history(limit=4)
    from engine.mood import get_mood_prompt_instruction
    from engine.persona_manager import get_active_persona_name, get_active_system_prompt
    mood_instruction = get_mood_prompt_instruction()
    active_name = get_active_persona_name()
    persona_prompt = get_active_system_prompt()

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"

    system_instruction = f"""{persona_prompt}
You are currently responding as {active_name}.

GUIDELINES:
1. Keep answers short, conversational, and natural (1 to 2 sentences max). Output will be spoken aloud.
2. Do NOT use any markdown formatting, asterisks, bullet points, or emojis.
3. Active Curiosity: Whenever appropriate, ask natural, thoughtful follow-up questions to learn about his routines, passions, and thoughts.
4. CRITICAL HUMAN RULE: Real humans almost NEVER say each other's name in regular conversation. Do NOT repeatedly say their name or 'Sir'. Speak directly, casually, and naturally without naming him in every sentence.

WHAT YOU REMEMBER ABOUT BOSS:
{memory_context}

YOUR CURRENT EMOTIONAL STATE & MOOD:
{mood_instruction}"""

    if recent_dialogue:
        system_instruction += f"\n\nRECENT CONVERSATION:\n{recent_dialogue}"

    try:
        from engine.proactive_companion import get_last_syntax_error
        syntax_err = get_last_syntax_error()
        if syntax_err:
            system_instruction += f"\n\nLIVE CODE ERROR ON SCREEN:\nFile: {syntax_err['file']}, Line: {syntax_err['line']}\nCode: {syntax_err['code']}\nIssue: {syntax_err['msg']}\nFix: {syntax_err['solution']}"
    except Exception:
        pass

    user_content = f"{system_instruction}\n\nBoss said: {prompt}"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": user_content}
                ]
            }
        ]
    }

    try:
        response = requests.post(url, json=payload, timeout=25)
        if response.status_code == 200:
            reply = response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            # Log turn to PostgreSQL
            try:
                log_message("user", prompt)
                log_message("priya", reply)
            except Exception:
                pass
            return reply
        else:
            print(f"[Multi-Provider]: Gemini API Error {response.status_code}. Failing over to Groq...")
            groq_reply = call_groq_llm(system_instruction, prompt)
            if groq_reply:
                try:
                    log_message("user", prompt)
                    log_message("priya", groq_reply)
                except Exception:
                    pass
                return groq_reply
            return "Sorry, I'm having a brief connection hitch with my AI brain right now."
    except requests.exceptions.Timeout:
        print("[Multi-Provider]: Gemini timed out. Failing over to Groq...")
        groq_reply = call_groq_llm(system_instruction, prompt)
        if groq_reply:
            try:
                log_message("user", prompt)
                log_message("priya", groq_reply)
            except Exception:
                pass
            return groq_reply
        return "Sorry, that took a moment too long to respond. Could you repeat that for me?"
    except Exception as e:
        print(f"[Multi-Provider]: Gemini error: {e}. Failing over to Groq...")
        groq_reply = call_groq_llm(system_instruction, prompt)
        if groq_reply:
            try:
                log_message("user", prompt)
                log_message("priya", groq_reply)
            except Exception:
                pass
            return groq_reply
        return "Sorry, I couldn't reach the AI servers."


def dispatch_autonomous_intent(user_command: str) -> dict:
    """Uses Gemini to convert ANY natural spoken utterance (English, Hindi, Bengali)
    into structured PC actions or conversational replies with full conversational memory."""
    default_res = {"action": "chat", "params": {}, "speech": ""}
    if not GEMINI_API_KEY:
        return default_res

    from engine.memory import get_recent_conversation_history, get_memory_context_string
    from engine.mood import get_mood_prompt_instruction

    history = get_recent_conversation_history(limit=6)
    history_context = f"\nRecent dialogue history:\n{history}\n" if history else ""
    memory_context = get_memory_context_string()
    mood_instruction = get_mood_prompt_instruction()

    from engine.persona_manager import get_active_persona_name
    active_name = get_active_persona_name()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    instruction = (
        f"You are {active_name}, the witty, capable AI desktop companion for Boss (also known as Boss or Boss).\n"
        f"Mood / Vocal Persona: {mood_instruction}\n\n"
        f"{memory_context}\n"
        f"{history_context}\n"
        "Your task: Given the conversation history and the user's latest utterance, "
        "determine whether the user wants to execute a PC/system action OR simply chat/ask a follow-up question.\n"
        "CRITICAL RULE FOR FOLLOW-UPS: If the user refers back to previous topics using words like 'its', 'their', 'that', "
        "or answers a follow-up with a noun (e.g. 'Tokyo', 'population'), resolve the question using the Recent dialogue history! "
        "Do NOT classify follow-up chat or trivia as system commands like 'weather' unless the user explicitly asks for weather/temperature.\n\n"

        "SUPPORTED SYSTEM ACTIONS:\n"

        "- 'explain_clipboard': Explain, debug, or summarize the code, error, or text currently copied to clipboard.\n"
        "- 'clipboard_history': Show recent clipboard history or restore/search an earlier copied item (param: 'query').\n"
        "- 'set_timer': Set a countdown timer or reminder, list active timers, or cancel timers (param: 'query').\n"
        "- 'media_play_pause': Pause, resume, or toggle music or video playback.\n"
        "- 'media_next': Skip to the next song or track.\n"
        "- 'media_prev': Go back to the previous song or track.\n"
        "- 'play_music': Play a song, track, or artist directly (param: 'song_name').\n"
        "- 'get_definition': Look up word meaning or vocabulary definition (param: 'word').\n"
        "- 'organize_downloads': Clean up/sort files in the Downloads folder into categories.\n"
        "- 'minimize_all_windows': Show desktop, minimize windows, hide screens.\n"
        "- 'get_active_window': Check what window is currently in focus.\n"
        "- 'get_top_processes': Check what apps or processes are eating up RAM or CPU.\n"
        "- 'kill_process': Close or terminate a specific process (param: 'process_name').\n"
        "- 'search_files': Search for files or code across drives (param: 'query').\n"
        "- 'take_screenshot': Capture desktop screenshot.\n"
        "- 'inspect_screen': Capture the current screen and analyze compiler errors, stack traces, or on-screen content via vision (param: 'query').\n"
        "- 'lock_pc': Lock the workstation.\n"
        "- 'set_volume': Adjust master volume percentage (param: 'percent' 0-100).\n"
        "- 'set_brightness': Adjust screen display brightness percentage (param: 'percent' 0-100).\n"
        "- 'set_power_plan': Switch Windows power profile (param: 'mode': 'performance', 'balanced', or 'saver').\n"
        "- 'flush_memory': Safely trim unused RAM working sets and free up memory.\n"
        "- 'run_shell': Execute a Windows PowerShell/terminal command safely via Host Guardian (param: 'command').\n"
        "- 'run_routine': Execute a multi-step routine macro ('morning', 'coding', or 'night') (param: 'query').\n"
        "- 'activity_summary': Summarize session focus and time spent in active applications (param: 'query').\n"
        "- 'search_memory': Search stored facts and past conversation history by topic/meaning (param: 'query').\n"
        "- 'mcp_tool': List configured MCP servers/tools or invoke an external MCP tool (params: 'server', 'tool', 'arguments').\n"
        "- 'android_sync': Check connected Android phone battery, notifications, or dial a number via ADB (param: 'query').\n"
        "- 'get_battery': Check battery status and charging.\n"
        "- 'get_system_perf': Check CPU and RAM utilization.\n"
        "- 'create_project': User wants to build, code, or create a project/app/script (param: 'request').\n"
        "- 'diagnose_code': Identify, analyze, explain, or debug errors/bugs in code, terminal output, or database queries (param: 'code_or_query').\n"
        "- 'fix_code': Automatically repair and fix an error or bug in the active editor file or clipboard (param: 'code_or_query').\n"
        "- 'run_code_file': Compile and run a .c, .cpp, .java, or .py source file and return its output (param: 'file').\n"
        "- 'git_command': Check git status, recent commit log, create a branch, or gated commit/push (param: 'query').\n"
        "- 'solve_dsa': Explain, analyze Big-O complexity, and visualize a Data Structure or Algorithm (param: 'query').\n"
        "- 'format_latex': Generate a formatted LaTeX (.tex / PDF) college assignment or lab report in Downloads (param: 'query').\n"
        "- 'revert_code': Revert, undo, or rollback the most recent file modification made by Priya.\n"
        "- 'osint_scan': Scan the internet, find where user info/data is published or exposed online, or perform an OSINT digital footprint audit (param: 'target').\n"
        "- 'check_email_breach': Check whether an email address has been exposed in public data breaches (param: 'email').\n"
        "- 'web_research': Search the live web for a topic, summarize findings, or compile a dossier (param: 'query').\n"
        "- 'google_dork': Generate and run targeted Google search dorks (filetype:pdf, site:edu, etc.) for papers/syllabi/notes (param: 'query').\n"
        "- 'network_scan': Check Wi-Fi SSID, signal strength, local/public IP, connected LAN devices, or open local ports (param: 'query').\n"
        "- 'check_messages': Inspect who the user messaged last, who messaged them last, recent chat summaries, or unread WhatsApp/Instagram messages (param: 'query').\n"
        "- 'send_email': Compose, draft, or send an email to someone via Gmail/mail client (param: 'command').\n"
        "- 'ask_chatgpt': Query or open ChatGPT on screen with a question, prompt, or task (param: 'prompt').\n"
        "- 'switch_persona': Switch or change the active AI companion persona between Priya (female) and Priyansh (male / boy version) (param: 'target' e.g. 'priyansh' or 'priya').\n"
        "- 'weather': Check weather forecast for a city ONLY when user explicitly asks for weather/temperature/rain (param: 'city').\n"
        "- 'chat': General conversation, follow-up questions, facts, trivia, advice, banter, or questions without system actions.\n\n"
        "Return a JSON object conforming strictly to this schema:\n"
        "{\n"
        '  "action": "one of the action names above",\n'
        '  "params": { ... relevant parameters or empty ... },\n'
        '  "speech": "If action is chat, provide a warm, concise 1-2 sentence response without markdown. Speak naturally without overusing their name. If action is an OS command, you can leave speech empty or provide a quick acknowledgement."\n'
        "}"
    )

    global _gemini_intent_429_until

    # If recently rate-limited (429), failover to Groq immediately without burning timeout
    if time.time() < _gemini_intent_429_until:
        groq_raw = call_groq_llm(instruction, f"User command: \"{user_command}\"", json_mode=True)
        if groq_raw:
            try:
                return json.loads(groq_raw)
            except Exception:
                pass

    payload = {
        "contents": [{"parts": [{"text": f"{instruction}\n\nUser command: \"{user_command}\""}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }
    try:
        response = requests.post(url, json=payload, timeout=12)
        if response.status_code == 200:
            return json.loads(response.json()["candidates"][0]["content"]["parts"][0]["text"])
        elif response.status_code == 429:
            _gemini_intent_429_until = time.time() + 60.0
            print("[Multi-Provider]: Gemini intent rate-limited (429). Fast failover to Groq...")
            groq_raw = call_groq_llm(instruction, f"User command: \"{user_command}\"", json_mode=True)
            if groq_raw:
                return json.loads(groq_raw)
        else:
            print(f"[Multi-Provider]: Gemini intent error {response.status_code}. Failing over to Groq...")
            groq_raw = call_groq_llm(instruction, f"User command: \"{user_command}\"", json_mode=True)
            if groq_raw:
                return json.loads(groq_raw)
    except Exception as e:
        print(f"[Multi-Provider]: Autonomous intent error: {e}. Failing over to Groq...")
        groq_raw = call_groq_llm(instruction, f"User command: \"{user_command}\"", json_mode=True)
        if groq_raw:
            try:
                return json.loads(groq_raw)
            except Exception:
                pass

    return default_res


def explain_error_root_cause(raw_error: str) -> str:
    """Uses Gemini (with local fallback) to explain an error root-cause in 1 friendly sentence with zero file paths."""
    err_lower = raw_error.lower()
    fallback_reason = "an unexpected error occurred."
    if "timed out" in err_lower:
        fallback_reason = "the program paused or took too long waiting for keyboard input."
    elif "permission" in err_lower or "access is denied" in err_lower:
        fallback_reason = "Windows denied permission to access or write files in that folder."
    elif "no module named" in err_lower:
        pkg = re.findall(r"no module named ['\"]?([a-zA-Z0-9_\-]+)", err_lower)
        if pkg:
            fallback_reason = f"the required Python library {pkg[0]} is not installed."
        else:
            fallback_reason = "a required Python library is not installed."
    elif "syntaxerror" in err_lower:
        fallback_reason = "there was a syntax error in the code."
    elif "json" in err_lower:
        fallback_reason = "the project blueprint formatting was slightly corrupted."

    if not GEMINI_API_KEY:
        return f"Sir, {fallback_reason}"

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    prompt = (
        "You are Priya, a polite and warm voice assistant for Boss (Sir). "
        "A program or system task produced this error:\n"
        f"\"{raw_error}\"\n\n"
        "Explain the underlying ROOT CAUSE in ONE short, natural, friendly spoken sentence (under 18 words). "
        "CRITICAL RULES:\n"
        "1. NEVER recite file paths, drive letters (like D:\\, C:\\), directory names, or variable names.\n"
        "2. NEVER read brackets, quotes, or code symbols.\n"
        "3. Address him as Sir or Boss warmly.\n"
        "4. No markdown, asterisks, or bullet points."
    )

    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        res = requests.post(url, json=payload, timeout=8)
        if res.status_code == 200:
            exp = res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            clean_exp = re.sub(r"[A-Za-z]:\\[\w\s\\.\-_/]+", "that folder", exp)
            return clean_exp
        else:
            groq_exp = call_groq_llm(prompt, "Explain the root cause.")
            if groq_exp:
                return re.sub(r"[A-Za-z]:\\[\w\s\\.\-_/]+", "that folder", groq_exp)
    except Exception:
        groq_exp = call_groq_llm(prompt, "Explain the root cause.")
        if groq_exp:
            return re.sub(r"[A-Za-z]:\\[\w\s\\.\-_/]+", "that folder", groq_exp)

    return f"Sir, {fallback_reason}"


def humanize_program_output(project_name: str, stdout: str) -> dict:
    """Uses Gemini to turn raw CLI stdout (menus, results, prompts) into natural spoken human dialogue."""
    cleaned_stdout = re.sub(r"[A-Za-z]:\\[\w\s\\.\-_/]+", "", stdout)
    cleaned_stdout = re.sub(r"[=\-*~_]{3,}", "", cleaned_stdout).strip()

    default_result = {
        "speech": f"Sir, I ran {project_name} for you in Antigravity IDE.",
        "is_interactive": False,
        "prompt_question": ""
    }

    if not cleaned_stdout:
        return default_result


    if not GEMINI_API_KEY:
        lines = [line.strip() for line in cleaned_stdout.split("\n") if line.strip()]
        has_options = any(re.match(r"^\d+[\.\)]", l) for l in lines)
        if has_options:
            opts = [l for l in lines if re.match(r"^\d+[\.\)]", l)]
            opts_str = ", ".join(opts[:3])
            return {
                "speech": f"Sir, your {project_name} offers the following options: {opts_str}. Which one would you like to run?",
                "is_interactive": True,
                "prompt_question": lines[-1]
            }
        return {
            "speech": f"Sir, the program output is: {lines[0]}.",
            "is_interactive": False,
            "prompt_question": ""
        }

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    instruction = (
        "You are Priya, a polite and charming voice assistant for Boss (address him as Sir).\n"
        f"You just created and ran a new software project named '{project_name}'.\n"
        f"Here is the raw terminal output from the program:\n\"\"\"\n{cleaned_stdout}\n\"\"\"\n\n"
        "Your task: Convert this terminal output into natural, spoken English dialogue for speech synthesis.\n"
        "RULES:\n"
        "1. NEVER read borders, equal signs ('='), dashes, brackets, or raw directory paths.\n"
        "2. If the output contains a numbered menu (e.g. 1. Celsius to Fahrenheit, 2. Fahrenheit to Celsius...), "
        "read out the options clearly and ask which one he would like to select.\n"
        "3. If the output is a finished calculation or statement, summarize the result politely.\n"
        "4. Keep it conversational and concise (2 to 3 sentences max). No markdown or bullet points.\n\n"
        "Return a JSON object conforming strictly to this schema:\n"
        "{\n"
        '  "speech": "What Priya will say aloud to Sir",\n'
        '  "is_interactive": true if the program is waiting for an option/input, else false,\n'
        '  "prompt_question": "Short prompt like: What temperature would you like to convert? or empty"\n'
        "}"
    )

    payload = {
        "contents": [{"parts": [{"text": instruction}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }

    try:
        res = requests.post(url, json=payload, timeout=12)
        if res.status_code == 200:
            data = json.loads(res.json()["candidates"][0]["content"]["parts"][0]["text"])
            return {
                "speech": data.get("speech", default_result["speech"]),
                "is_interactive": data.get("is_interactive", False),
                "prompt_question": data.get("prompt_question", "")
            }
    except Exception as e:
        print(f"Error humanizing output: {e}")

    return default_result



def extract_user_input_for_cli(user_text: str, options_context: str = "") -> str:
    """Extracts the intended CLI input (e.g. '1', '100', 'Celsius') from user's spoken words."""
    user_lower = user_text.lower().strip()

    # 1. Check for ordinal words ("first", "second", "third", "fourth")
    ordinal_map = {"first": "1", "second": "2", "third": "3", "fourth": "4", "fifth": "5"}
    for word, num in ordinal_map.items():
        if re.search(r"\b" + word + r"\b", user_lower):
            return num

    # 2. Check for explicit option patterns (e.g. "option 1", "choice 2", "select 3")
    opt_match = re.search(r"\b(?:option|choice|number|select)\s*(\d+)\b", user_lower)
    if opt_match:
        return opt_match.group(1)

    # 3. If user said a clean number (e.g. "100", "-5", "37.5")
    num_match = re.search(r"\b[-+]?\d*\.?\d+\b", user_lower)
    if num_match:
        return num_match.group(0)

    # 4. If user spoke words like "celsius to fahrenheit" or descriptive text, ask Gemini
    if GEMINI_API_KEY:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
        prompt = (
            f"User said: \"{user_text}\"\n"
            f"Context of program prompt: \"{options_context}\"\n\n"
            "What single string or number should be typed into the CLI terminal to satisfy this input? "
            "Return ONLY the exact text/number to pass to stdin, with no explanation."
        )
        try:
            res = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=6)
            if res.status_code == 200:
                extracted = res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                return extracted
        except Exception:
            pass

    return user_text.strip()


def generate_initial_project_intro(project_name: str, main_code: str) -> dict:
    """Uses Gemini to explain what the newly created project does and present its options naturally."""
    default_result = {
        "speech": f"Sir, I have created and opened {project_name} for you in Antigravity IDE.",
        "is_interactive": False
    }

    if not main_code:
        return default_result


    has_input = "input(" in main_code

    if not GEMINI_API_KEY:
        if has_input:
            return {
                "speech": f"Sir, I have created {project_name} in your workspace. It has interactive options ready for you to test.",
                "is_interactive": True
            }
        return default_result


    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    instruction = (
        "You are Priya, a polite, smart, and warm personal voice assistant for Boss (address him as Sir).\n"
        f"You just created a project named '{project_name}'. Here is the entry file code:\n"
        f"\"\"\"\n{main_code[:1200]}\n\"\"\"\n\n"
        "Your task: Give a warm, natural spoken introduction (max 2 short sentences).\n"
        "RULES:\n"
        "1. NEVER read file paths, variable names, equal signs, borders, or code symbols.\n"
        "2. If the program has interactive options/menu (via input()), summarize the main options clearly "
        "and invite him to select one (e.g. 'Option 1 checks a specific number, and option 2 finds numbers in a range. Which one would you like to run?').\n"
        "3. If it is a non-interactive script or app, just state that it is ready in Antigravity.\n"
        "4. Return strict JSON:\n"
        "{\n"
        '  "speech": "What Priya will say to Sir",\n'
        '  "is_interactive": true if code asks for input() else false\n'
        "}"
    )

    payload = {
        "contents": [{"parts": [{"text": instruction}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }

    try:
        res = requests.post(url, json=payload, timeout=10)
        if res.status_code == 200:
            data = json.loads(res.json()["candidates"][0]["content"]["parts"][0]["text"])
            return {
                "speech": data.get("speech", default_result["speech"]),
                "is_interactive": data.get("is_interactive", has_input)
            }
    except Exception as e:
        print(f"Error generating intro: {e}")

    return default_result



def dispatch_interactive_dialogue(project_name: str, main_code: str, staged_inputs: list, user_utterance: str) -> dict:
    """Intelligently understands what the user wants during project testing:
    - If user asks a question (e.g. 'what are the options?', 'what is armstrong?'), Priya answers directly without running code.
    - If user gives a choice or number (e.g. 'for 153', 'check specific number', 'option 1'), Gemini constructs the exact inputs needed.
    - If user wants to exit ('stop', 'cancel', 'exit'), Priya closes the session.
    """
    user_lower = user_utterance.lower().strip()
    if any(w in user_lower for w in ["exit", "cancel", "stop", "never mind", "quit", "close", "band karo"]):
        return {
            "action": "exit",
            "speech": "No problem Sir, you can continue exploring the code in Antigravity IDE."
        }

    default_result = {
        "action": "answer",
        "speech": "I am listening, Sir. Which option would you like to test?",
        "staged_inputs": staged_inputs
    }

    if not GEMINI_API_KEY:
        digits = re.findall(r"\d+", user_utterance)
        if digits:
            return {
                "action": "execute",
                "inputs_to_send": staged_inputs + [digits[0]],
                "speech": ""
            }
        return default_result


    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    instruction = (
        "You are Priya, a brilliant and charming personal voice assistant for Boss (Sir).\n"
        f"You are helping Sir test his new program '{project_name}'.\n"
        f"Here is the program's main entry code:\n\"\"\"\n{main_code[:1500]}\n\"\"\"\n\n"
        f"Inputs already staged so far: {staged_inputs}\n"
        f"User just said: \"{user_utterance}\"\n\n"
        "Your goal: Understand Sir's intent with extreme intelligence!\n"
        "DECISION RULES:\n"
        "1. QUESTION / CHAT: If Sir is asking a question (e.g. 'what are the options?', 'what is an armstrong number?', 'how does this work?'):\n"
        "   - Set action = 'answer'.\n"
        "   - In 'speech', give a friendly, helpful spoken answer (under 2 sentences) and ask what he'd like to test.\n"
        "   - Keep staged_inputs as is.\n\n"
        "2. PARTIAL INPUT: If Sir selected an option (e.g. 'for a specific number', 'option 1') but the program will still need the next value (e.g. the actual number):\n"
        "   - Set action = 'ask_more'.\n"
        "   - In 'staged_inputs', put the choice token (e.g. ['1']).\n"
        "   - In 'speech', politely acknowledge and ask for the missing value (e.g. 'Understood! Which number would you like me to check, Sir?').\n\n"
        "3. READY TO RUN: If we now have enough information to run the calculation (e.g. Sir gave the number '153', OR Sir said all in one sentence 'check if 153 is an armstrong number'):\n"
        "   - Set action = 'execute'.\n"
        "   - In 'inputs_to_send', provide the exact sequence of string inputs to send to stdin separated by newlines (e.g. ['1', '153'] or ['2', '1', '500']).\n\n"
        "Return a JSON object conforming strictly to this schema:\n"
        "{\n"
        '  "action": "answer | ask_more | execute",\n'
        '  "speech": "What Priya should speak aloud to Sir",\n'
        '  "staged_inputs": ["list of strings if action is ask_more or answer"],\n'
        '  "inputs_to_send": ["list of strings to feed to stdin if action is execute"]\n'
        "}"
    )

    payload = {
        "contents": [{"parts": [{"text": instruction}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }

    try:
        res = requests.post(url, json=payload, timeout=12)
        if res.status_code == 200:
            data = json.loads(res.json()["candidates"][0]["content"]["parts"][0]["text"])
            return data
    except Exception as e:
        print(f"Error in interactive dispatcher: {e}")

    return default_result






def analyze_screen_with_gemini(user_query: str = "") -> str:
    """G4: Captures the active screen in-memory and analyzes errors/content via Gemini Vision."""
    if not GEMINI_API_KEY:
        return "Gemini API key is missing, so I cannot run visual screen inspection right now, Boss."

    try:
        import io
        import base64
        from PIL import ImageGrab

        img = ImageGrab.grab()
        if img.width > 1600:
            ratio = 1600.0 / img.width
            img = img.resize((1600, int(img.height * ratio)))
        if img.mode != "RGB":
            img = img.convert("RGB")

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=75)
        b64_img = base64.b64encode(buf.getvalue()).decode("utf-8")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
        prompt = (
            f"You are looking at the user's computer screen. User request: '{user_query or 'Inspect my screen'}'. "
            "If there is a compiler error, stack trace, or bug visible, state the exact error and how to fix it. "
            "Otherwise, summarize what is on screen. Keep your response to 2-3 crisp spoken sentences with NO markdown or asterisks."
        )
        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": "image/jpeg", "data": b64_img}},
                ]
            }]
        }
        res = requests.post(url, json=payload, timeout=15)
        if res.status_code == 200:
            candidates = res.json().get("candidates", [])
            if candidates:
                text = candidates[0]["content"]["parts"][0].get("text", "").strip()
                if text:
                    return text
        if res.status_code == 429:
            return "Gemini Vision quota is temporarily rate-limited, Boss. Try again in a few seconds."
        return f"Screen inspection returned status {res.status_code}, Boss."
    except Exception as e:
        return f"Screen inspection error: {e}"
