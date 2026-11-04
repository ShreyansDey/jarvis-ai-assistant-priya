import sys
import os
import time
import json
import re
import subprocess
import requests
from dotenv import load_dotenv
from engine.apis import (
    humanize_program_output,
    explain_error_root_cause,
    extract_user_input_for_cli,
    generate_initial_project_intro,
    dispatch_interactive_dialogue,
)

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

USER_NAME = os.getenv("USER_NAME", "Boss")
ANTIGRAVITY_PATH = os.getenv(
    "ANTIGRAVITY_PATH",
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Antigravity IDE\Antigravity IDE.exe")
)
DEFAULT_WORKSPACE = os.getenv("WORKSPACE_DIR", os.path.join(os.path.expanduser("~"), "Projects"))
BASE_DIR = DEFAULT_WORKSPACE

# In-memory conversational state
session = {
    "is_awaiting_details": False,
    "awaiting_timestamp": 0.0,
    "pending_request": "",
    "detected_language": "Python",
    # Interactive project testing state
    "is_in_interactive_mode": False,
    "active_project_dir": "",
    "active_entry_file": "",
    "active_project_name": "",
    "active_main_code": "",
    "staged_inputs": [],
}


def is_in_project_mode() -> bool:
    """Returns True if Priya is waiting for project naming/location details."""
    if session.get("is_awaiting_details", False):
        if time.time() - session.get("awaiting_timestamp", 0.0) > 90.0:
            session["is_awaiting_details"] = False
            session["pending_request"] = ""
            return False
        return True
    return False


def is_in_interactive_program_mode() -> bool:
    """Returns True if Priya is actively testing an interactive program with the user."""
    return session.get("is_in_interactive_mode", False)


def cancel_interactive_program_mode() -> str:
    """Cancels the interactive program testing session."""
    session["is_in_interactive_mode"] = False
    session["staged_inputs"] = []
    session["active_main_code"] = ""
    return "No problem Sir, you can continue exploring and running the code directly in Antigravity IDE."


def is_project_request(command: str) -> bool:
    """Intelligently detects if the user is asking to build or write a project/program."""
    cmd = command.lower()
    actions = [
        "build", "make", "create", "write", "code", 
        "start", "develop", "generate", "banao", "lekho"
    ]
    targets = [
        "project", "program", "app", "application", "script", 
        "tool", "software", "bot", "game", "website", "desktop app"
    ]
    has_action = any(a in cmd for a in actions)
    has_target = any(t in cmd for t in targets)
    return has_action and has_target


def detect_language(text: str) -> str:
    """Infers programming language from user request."""
    text_lower = text.lower()
    if "python" in text_lower:
        return "Python"
    elif any(k in text_lower for k in ["javascript", "js", "node"]):
        return "JavaScript"
    elif any(k in text_lower for k in ["html", "css", "website", "web page"]):
        return "Web"
    elif any(k in text_lower for k in ["c++", "cpp"]):
        return "CPP"
    elif " c " in f" {text_lower} " or text_lower.startswith("c "):
        return "C_prog"
    elif "java" in text_lower:
        return "Java"
    return "Python"


def initiate_project_workflow(command: str) -> str:
    """Begins the interactive multi-turn project creation dialogue."""
    lang = detect_language(command)
    session["is_awaiting_details"] = True
    session["awaiting_timestamp"] = time.time()
    session["pending_request"] = command
    session["detected_language"] = lang

    return (
        f"I'm ready to build that {lang} project for you, Sir! "
        f"What should we name the project, and should I save it in your {lang} workspace, "
        f"or do you have a specific folder in mind?"
    )


def cancel_project_workflow() -> str:
    """Cancels any pending project creation."""
    session["is_awaiting_details"] = False
    session["pending_request"] = ""
    return "Cancelled project creation."


def clean_error_message(error: Exception) -> str:
    """Translates raw exceptions into clean, natural human explanations without reading file paths."""
    return explain_error_root_cause(str(error))


def build_and_run_project(user_reply: str) -> str:
    """Uses Gemini to architect, generate, save, open in Antigravity, and run the project."""
    if not GEMINI_API_KEY:
        session["is_awaiting_details"] = False
        return "I need a Gemini API key configured to architect and generate projects."

    original_prompt = session.get("pending_request") or user_reply
    default_lang = session.get("detected_language") or detect_language(user_reply)

    system_instruction = (
        f"You are an elite Senior Software Architect AI for {USER_NAME}.\n"
        "Your task is to scaffold, design, and write a complete, working software project.\n\n"
        f"The root projects directory on Windows is: {BASE_DIR}\n"
        f"By default, organize by language under {BASE_DIR}\\{default_lang}\\, "
        "OR carefully follow any specific naming/location instructions provided by the user in their reply.\n"
        "The user may give instructions in English, Bengali, or Hindi (e.g. 'Shaan ke andar Python me SaveKaro', 'Shaan er moddhe ekta Web folder e rakho').\n\n"
        "Generate full, complete, production-ready code for every file. "
        "Do NOT leave placeholders, TODOs, or ellipses ('...').\n\n"
        "Return a JSON object conforming strictly to this schema:\n"
        "{\n"
        '  "project_name": "Folder_Name_Without_Spaces",\n'
        '  "language": "Python | JavaScript | Web | C_prog | etc.",\n'
        f'  "target_directory": "{BASE_DIR}\\\\<Language>\\\\<ProjectName>",\n'
        '  "description": "Short explanation of the project",\n'
        '  "files": [\n'
        '    {\n'
        '      "relative_path": "main.py or index.html or filename",\n'
        '      "content": "Complete code content of this file"\n'
        '    }\n'
        '  ],\n'
        '  "entry_file": "relative path of the entry file (e.g. main.py or index.html)",\n'
        '  "is_runnable_python": true or false\n'
        "}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3-flash-preview:generateContent?key={GEMINI_API_KEY}"
    user_message = f"Original Project Request: {original_prompt}\nUser Location/Naming Instructions: {user_reply}"

    payload = {
        "contents": [{"parts": [{"text": f"{system_instruction}\n\n{user_message}"}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }

    try:
        response = requests.post(url, json=payload, timeout=30)
        if response.status_code != 200:
            session["is_awaiting_details"] = False
            return f"Sorry {USER_NAME}, I had trouble connecting to my architecture engine."

        result_text = response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        cleaned_json = re.sub(r"^```(?:json)?\s*", "", result_text)
        cleaned_json = re.sub(r"\s*```$", "", cleaned_json).strip()

        try:
            data = json.loads(cleaned_json)
        except Exception:
            # Extract first complete JSON object if model appended trailing explanations
            match = re.search(r"(\{[\s\S]*\})", cleaned_json)
            if match:
                candidate = match.group(1).strip()
                try:
                    data = json.loads(candidate)
                except Exception:
                    # Fix unescaped backslashes in Windows file paths
                    candidate_clean = re.sub(r'\\(?![/"\\bfnrtu])', r'\\\\', candidate)
                    data = json.loads(candidate_clean)
            else:
                raise ValueError("Could not extract valid project JSON")

        target_dir = data.get("target_directory")
        if not target_dir or not os.path.isabs(target_dir):
            proj_name = data.get("project_name", "New_Project").replace(" ", "_")
            lang = data.get("language", default_lang)
            target_dir = os.path.join(BASE_DIR, lang, proj_name)

        # 1. Create project directories
        os.makedirs(target_dir, exist_ok=True)

        # 2. Write all generated files
        created_files = []
        for f in data.get("files", []):
            rel_path = f.get("relative_path")
            content = f.get("content", "")
            if rel_path:
                full_path = os.path.abspath(os.path.join(target_dir, rel_path))
                # Security Guardrail: Prevent directory traversal outside target_dir
                if not full_path.startswith(os.path.abspath(target_dir)):
                    print(f"[Security Notice]: Blocked path traversal attempt: {rel_path}")
                    continue
                os.makedirs(os.path.dirname(full_path), exist_ok=True)
                with open(full_path, "w", encoding="utf-8") as out_file:
                    out_file.write(content)
                created_files.append(rel_path)

        # 3. Open the entire workspace in Antigravity IDE
        if os.path.exists(ANTIGRAVITY_PATH):
            subprocess.Popen([ANTIGRAVITY_PATH, target_dir])
        else:
            # Fallback if Antigravity is opened via system explorer
            subprocess.Popen(["explorer.exe", target_dir])

        # 4. If it's a runnable Python project, inspect and execute
        output_note = ""
        entry_file = data.get("entry_file", "main.py")
        if data.get("is_runnable_python", False) and entry_file.endswith(".py"):
            entry_path = os.path.join(target_dir, entry_file)
            if os.path.exists(entry_path):
                python_exe = sys.executable

                # Extract content of the main entry file
                main_code = ""
                for file_obj in data.get("files", []):
                    if file_obj.get("relative_path") == entry_file:
                        main_code = file_obj.get("content", "")
                        break

                proj_name = data.get("project_name", "your project")

                # If the script has interactive input() menus, introduce options without blind stdin
                if "input(" in main_code:
                    intro_info = generate_initial_project_intro(proj_name, main_code)
                    output_note = " " + intro_info.get("speech", "")
                    session["is_in_interactive_mode"] = True
                    session["active_project_dir"] = target_dir
                    session["active_entry_file"] = entry_file
                    session["active_project_name"] = proj_name
                    session["active_main_code"] = main_code
                    session["staged_inputs"] = []
                else:
                    # Non-interactive script: execute directly with zero stdin
                    try:
                        run_res = subprocess.run(
                            [python_exe, entry_path],
                            capture_output=True,
                            text=True,
                            timeout=5,
                            cwd=target_dir,
                        )
                        if run_res.stdout:
                            summary_info = humanize_program_output(proj_name, run_res.stdout)
                            output_note = " " + summary_info.get("speech", "")
                        elif run_res.stderr:
                            output_note = " The program completed with a notice in the terminal."
                    except subprocess.TimeoutExpired:
                        output_note = " The program is running in Antigravity IDE."

        session["is_awaiting_details"] = False
        session["pending_request"] = ""

        proj_name = data.get("project_name", "your project")
        file_count = len(created_files)
        lang = data.get("language", default_lang)
        return (
            f"All set, Sir! I have created {proj_name} with {file_count} files in your {lang} workspace "
            f"and opened it in Antigravity IDE.{output_note}"
        )

    except Exception as e:
        session["is_awaiting_details"] = False
        reason = clean_error_message(e)
        return f"Sorry Sir, {reason}"


def handle_interactive_program_input(user_utterance: str) -> str:
    """Intelligently understands user questions, choices, or values, executing cleanly without terminal garbage."""
    user_lower = user_utterance.lower().strip()
    if any(w in user_lower for w in ["cancel", "stop", "never mind", "exit", "close", "quit", "band karo"]):
        return cancel_interactive_program_mode()

    target_dir = session.get("active_project_dir", "")
    entry_file = session.get("active_entry_file", "main.py")
    proj_name = session.get("active_project_name", "your project")
    main_code = session.get("active_main_code", "")
    staged_inputs = session.get("staged_inputs", [])

    if not target_dir or not os.path.exists(target_dir):
        session["is_in_interactive_mode"] = False
        return "I couldn't locate the active project directory."

    entry_path = os.path.join(target_dir, entry_file)
    if not main_code and os.path.exists(entry_path):
        try:
            with open(entry_path, "r", encoding="utf-8") as f:
                main_code = f.read()
        except Exception:
            main_code = ""

    # Intelligently dispatch user intent via Gemini
    dispatch = dispatch_interactive_dialogue(proj_name, main_code, staged_inputs, user_utterance)
    action = dispatch.get("action", "answer")

    if action == "exit":
        session["is_in_interactive_mode"] = False
        return dispatch.get("speech", "Exited testing mode.")

    elif action == "answer":
        return dispatch.get("speech", "Which option would you like to select, Sir?")

    elif action == "ask_more":
        session["staged_inputs"] = dispatch.get("staged_inputs", staged_inputs)
        return dispatch.get("speech", "Which number or value would you like to enter, Sir?")

    elif action == "execute":
        inputs_to_send = dispatch.get("inputs_to_send", staged_inputs)
        input_payload = "\n".join(inputs_to_send) + "\n\n"

        python_exe = sys.executable

        try:
            run_res = subprocess.run(
                [python_exe, entry_path],
                input=input_payload,
                capture_output=True,
                text=True,
                timeout=5,
                cwd=target_dir,
            )

            stdout = run_res.stdout or ""
            stderr = run_res.stderr or ""

            session["is_in_interactive_mode"] = False
            session["staged_inputs"] = []
            session["active_main_code"] = ""

            if stdout:
                summary = humanize_program_output(proj_name, stdout)
                return summary.get("speech", "The program finished successfully, Sir.")
            elif stderr:
                return f"Sir, {clean_error_message(Exception(stderr))}"
            else:
                return "The program completed with no additional output."

        except subprocess.TimeoutExpired:
            session["is_in_interactive_mode"] = False
            return "The program took a while to respond, but it is running in Antigravity IDE, Sir."
        except Exception as e:
            session["is_in_interactive_mode"] = False
            return f"Sorry Sir, {clean_error_message(e)}"

