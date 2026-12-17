"""
Priya Unified FastAPI Web & WebSocket Server
Connects the HTML5/CSS3 frontend HUD to the Python engine core and PostgreSQL memory.
"""
import os
import sys
import re
import json
import asyncio
from typing import List
from contextlib import asynccontextmanager
import psutil
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import secrets
from pydantic import BaseModel, Field

# Ensure backend root and project root are in sys.path
backend_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(backend_dir)
for p in (backend_dir, project_root):
    if p not in sys.path:
        sys.path.insert(0, p)

# Bridge module identity so 'engine.*' and 'backend.engine.*' are identical across all threads
import engine.persona_manager as _pm
import engine.audio as _aud
import engine.orchestrator as _orch

sys.modules['backend.engine.persona_manager'] = _pm
sys.modules['backend.engine.audio'] = _aud
sys.modules['backend.engine.orchestrator'] = _orch

from engine.commands import process_command
from engine.mood import get_current_mood
from engine.memory import recall_memories

# WebSocket Connection Manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self._lock = None

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        if self._lock is None:
            self._lock = asyncio.Lock()
        async with self._lock:
            for connection in list(self.active_connections):
                try:
                    await connection.send_text(json.dumps(message))
                except Exception:
                    pass

manager = ConnectionManager()

# Background Metrics Broadcaster
async def metrics_worker():
    """Broadcasts CPU, RAM, and Mood metrics to connected UI clients every 2 seconds."""
    while True:
        try:
            if manager.active_connections:
                cpu = psutil.cpu_percent()
                ram = psutil.virtual_memory().percent
                mood = get_current_mood()

                await manager.broadcast({
                    "type": "metrics",
                    "cpu": cpu,
                    "ram": ram,
                    "affection": mood.get("affection", 50),
                    "patience": mood.get("patience", 85),
                    "mood": mood.get("mood", "caring"),
                    "mood_reason": mood.get("mood_reason", f"Ready to assist {USER_NAME}.")
                })
        except Exception:
            pass
        await asyncio.sleep(2)

server_loop = None

def broadcast_state(mode: str, caption: str = "", metadata: dict = None):
    """Thread-safe state broadcaster called from foreground voice engine or commands."""
    global server_loop
    if manager.active_connections and server_loop and server_loop.is_running():
        try:
            asyncio.run_coroutine_threadsafe(
                manager.broadcast({
                    "type": "state_change",
                    "mode": mode,
                    "caption": caption,
                    "metadata": metadata or {}
                }),
                server_loop
            )
        except Exception:
            pass

_dialogue_history = []
MAX_DIALOGUE_HISTORY = 40

def broadcast_dialogue(sender: str, text: str):
    """Broadcasts dialogue bubbles to all connected Web HUD clients and buffers history."""
    global server_loop, _dialogue_history
    if text and text.strip():
        clean_text = text.strip()
        if not _dialogue_history or _dialogue_history[-1].get("text") != clean_text:
            _dialogue_history.append({"sender": sender, "text": clean_text})
            if len(_dialogue_history) > MAX_DIALOGUE_HISTORY:
                _dialogue_history.pop(0)

    if manager.active_connections and server_loop and server_loop.is_running():
        try:
            asyncio.run_coroutine_threadsafe(
                manager.broadcast({
                    "type": "dialogue",
                    "sender": sender,
                    "text": text
                }),
                server_loop
            )
        except Exception:
            pass

def broadcast_persona_change(persona_data: dict):
    """Broadcasts dynamic persona and UI skin switch to all connected HUD clients."""
    global server_loop
    if manager.active_connections and server_loop and server_loop.is_running():
        try:
            asyncio.run_coroutine_threadsafe(
                manager.broadcast({
                    "type": "persona_changed",
                    "persona": persona_data.get("id"),
                    "name": persona_data.get("name"),
                    "gender": persona_data.get("gender"),
                    "ui_theme": persona_data.get("ui_theme")
                }),
                server_loop
            )
        except Exception:
            pass

@asynccontextmanager
async def lifespan(app: FastAPI):
    global server_loop
    server_loop = asyncio.get_running_loop()
    worker_task = asyncio.create_task(metrics_worker())

    from engine.orchestrator import set_state_callback, set_dialogue_callback, is_engine_awake
    from engine.audio import set_speech_callback
    from engine.persona_manager import register_persona_change_listener, get_active_persona_name, get_active_persona_id

    set_state_callback(broadcast_state)
    set_dialogue_callback(broadcast_dialogue)
    register_persona_change_listener(broadcast_persona_change)

    def handle_speech_event(is_speaking: bool, text: str):
        active_name = get_active_persona_name()
        active_id = get_active_persona_id()
        if is_speaking:
            broadcast_state("speaking", f"{active_name}: {text}", {"speaking": True, "text": text, "persona": active_id})
            broadcast_dialogue(active_id, text)
        else:
            if is_engine_awake():
                broadcast_state("listening", "Listening to your voice...", {"speaking": False, "listening": True, "persona": active_id})
            else:
                broadcast_state("idle", f"Standing by. Say 'Hey {active_name}' to speak.", {"speaking": False, "persona": active_id})

    set_speech_callback(handle_speech_event)

    yield
    worker_task.cancel()

app = FastAPI(title="Priya AI Assistant HUD Server", lifespan=lifespan)

# Environment & Security Configuration
SERVER_HOST = os.getenv("SERVER_HOST", "127.0.0.1").strip()
SERVER_PORT = int(os.getenv("SERVER_PORT", "8000"))
API_TOKEN = os.getenv("API_TOKEN", "").strip()
USER_NAME = os.getenv("USER_NAME", "Boss").strip()

# Hardened CORS policy: Localhost by default; customizable via ALLOWED_ORIGINS
allowed_origins_env = os.getenv("ALLOWED_ORIGINS")
if allowed_origins_env:
    allowed_origins = [o.strip() for o in allowed_origins_env.split(",") if o.strip()]
elif SERVER_HOST in ["127.0.0.1", "localhost"]:
    allowed_origins = [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
else:
    allowed_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

frontend_dir = os.path.join(project_root, "frontend")

# Command Request Schema
class CommandRequest(BaseModel):
    command: str = Field(..., max_length=2048, description="User command bounded to 2048 chars to mitigate ReDoS and buffer bloat")
    mute_speech: bool = False
    token: str = Field("", max_length=256, description="Optional security token bounded to 256 chars")

_chat_session_active = False

def is_request_authorized(provided_token: str = "", headers=None) -> bool:
    """Verifies optional API_TOKEN using constant-time comparison to prevent timing attacks."""
    if not API_TOKEN:
        return True
    if provided_token and secrets.compare_digest(provided_token, API_TOKEN):
        return True
    if headers:
        auth_header = headers.get("authorization", "") or headers.get("x-api-token", "")
        if auth_header.startswith("Bearer "):
            auth_header = auth_header[7:].strip()
        if auth_header and secrets.compare_digest(auth_header, API_TOKEN):
            return True
    return False

@app.post("/api/command")
async def execute_command(req: CommandRequest):
    """Executes a command and speaks response aloud."""
    if not is_request_authorized(req.token):
        return {"status": "unauthorized", "reply": "Access Denied: Invalid security token."}
    global _chat_session_active
    cmd = req.command.strip()
    if not cmd:
        return {"status": "error", "reply": "Empty command"}

    from engine.audio import set_speech_muted
    set_speech_muted(req.mute_speech)

    print(f"\n[Web HUD / You]: {cmd}", flush=True)
    broadcast_dialogue("user", cmd)

    from engine.orchestrator import set_engine_awake
    cmd_lower = cmd.lower()
    has_wake = "hey priya" in cmd_lower or "priya" in cmd_lower
    is_sleep_cmd = any(w in cmd_lower for w in ["go to sleep", "sleep", "standby", "dismiss", "goodbye", "bye priya", "that's all"])

    if is_sleep_cmd:
        _chat_session_active = False
        set_engine_awake(False)
        from engine.persona_manager import get_active_persona_id, get_active_persona_name
        from engine.audio import speak
        active_name = get_active_persona_name()
        active_id = get_active_persona_id()
        sleep_msg = f"Going on standby. Call me if you need me, Boss!"
        speak(sleep_msg)
        broadcast_dialogue(active_id, sleep_msg)
        broadcast_state("idle", f"Standing by. Say 'Hey {active_name}' to speak.")
        return {"status": "sleep", "reply": sleep_msg}

    # Typing directly in Web HUD is an intentional command — strip any wake word and execute!
    clean_exec = re.sub(r'^(hey\s+)?(priya|priyansh)\b[,:\s]*', '', cmd, flags=re.IGNORECASE).strip()
    if clean_exec:
        cmd = clean_exec
    else:
        _chat_session_active = True
        set_engine_awake(True)
        from engine.persona_manager import get_active_greeting, get_active_persona_id
        from engine.audio import speak
        active_id = get_active_persona_id()
        greeting = get_active_greeting()
        speak(greeting)
        broadcast_dialogue(active_id, greeting)
        return {"status": "awake", "reply": greeting}

    _chat_session_active = True
    set_engine_awake(True)

    broadcast_state("thinking", f'Thinking: "{cmd}"', {"heard": cmd})

    # Capture replies during execution to guarantee delivery even if WebSocket reconnects
    captured_replies = []
    def _speech_capture(spoken_text: str):
        if spoken_text and spoken_text.strip():
            captured_replies.append(spoken_text.strip())

    from engine.audio import register_speech_listener, unregister_speech_listener
    register_speech_listener(_speech_capture)
    try:
        from engine.commands import process_command
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, process_command, cmd)
    finally:
        unregister_speech_listener(_speech_capture)

    final_reply = " ".join(captured_replies) if captured_replies else "Executed command, Boss!"
    return {
        "status": "success",
        "command": cmd,
        "reply": final_reply
    }

@app.get("/api/status")
async def get_system_status():
    """Returns Priya's emotional state, memory summary, and hardware stats."""
    mood = get_current_mood()
    return {
        "mood": mood,
        "cpu": psutil.cpu_percent(),
        "ram": psutil.virtual_memory().percent,
        "memories": recall_memories(limit=5)
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    global _chat_session_active
    from engine.persona_manager import (
        get_active_persona,
        get_active_persona_name,
        get_active_persona_id,
        get_active_wake_words,
        get_active_greeting
    )
    # Validate optional security token
    token = websocket.query_params.get("token", "")
    if not is_request_authorized(token):
        await websocket.close(code=1008)
        return

    await manager.connect(websocket)
    try:
        # Immediately sync current status, persona & memory to newly connected client
        mood = get_current_mood()
        active_persona = get_active_persona()
        active_name = active_persona.get("name", "Priya")
        active_id = active_persona.get("id", "priya")

        await websocket.send_text(json.dumps({
            "type": "persona_changed",
            "persona": active_id,
            "name": active_name,
            "gender": active_persona.get("gender", "female"),
            "ui_theme": active_persona.get("ui_theme", "priya")
        }))
        await websocket.send_text(json.dumps({
            "type": "state_change",
            "mode": "idle",
            "caption": f"Standing by. Say 'Hey {active_name}' to speak."
        }))
        await websocket.send_text(json.dumps({
            "type": "metrics",
            "cpu": psutil.cpu_percent(),
            "ram": psutil.virtual_memory().percent,
            "affection": mood.get("affection", 50),
            "patience": mood.get("patience", 85),
            "mood": mood.get("mood", "caring"),
            "mood_reason": mood.get("reason") or mood.get("mood_reason") or f"Ready to assist {USER_NAME}."
        }))

        # Replay dialogue history to newly connected/refreshed client for seamless sync
        for item in list(_dialogue_history):
            try:
                await websocket.send_text(json.dumps({
                    "type": "dialogue",
                    "sender": item["sender"],
                    "text": item["text"]
                }))
            except Exception:
                pass

        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                active_persona = get_active_persona()
                active_name = active_persona.get("name", "Priya")
                active_id = active_persona.get("id", "priya")
                active_wakes = get_active_wake_words()

                if msg.get("type") == "wake_up":
                    print(f"\n[Web HUD]: Mic button clicked — waking {active_name} up.", flush=True)
                    _chat_session_active = True
                    from engine.orchestrator import set_engine_awake
                    from engine.audio import speak, is_speaking, stop_speaking
                    if is_speaking():
                        stop_speaking()
                    set_engine_awake(True)
                    speak(get_active_greeting())

                elif msg.get("type") == "user_command":
                    cmd = msg.get("command", "").strip()
                    mute = bool(msg.get("mute_speech", False))
                    from engine.audio import set_speech_muted, is_speaking, stop_speaking
                    if is_speaking():
                        stop_speaking()
                    set_speech_muted(mute)
                    if cmd:
                        print(f"\n[Web HUD / You]: {cmd}", flush=True)
                        broadcast_dialogue("user", cmd)

                        from engine.orchestrator import set_engine_awake
                        cmd_lower = cmd.lower()
                        has_wake = any(w in cmd_lower for w in active_wakes)
                        sleep_triggers = ["go to sleep", "sleep", "standby", "dismiss", "goodbye", f"bye {active_name.lower()}", "that's all"]
                        is_sleep_cmd = any(w in cmd_lower for w in sleep_triggers)

                        if is_sleep_cmd:
                            _chat_session_active = False
                            set_engine_awake(False)
                            from engine.audio import speak
                            sleep_msg = "Going on standby. Call me if you need me, Boss!"
                            speak(sleep_msg)
                            broadcast_dialogue(active_id, sleep_msg)
                            broadcast_state("idle", f"Standing by. Say 'Hey {active_name}' to speak.")
                            continue

                        # Typing directly into Web HUD is an intentional command — strip any wake word and execute!
                        wake_pattern = r'^(hey\s+)?(' + '|'.join(re.escape(w.replace('hey ', '')) for w in active_wakes) + r')\b[,:\s]*'
                        clean_exec = re.sub(wake_pattern, '', cmd, flags=re.IGNORECASE).strip()
                        if clean_exec:
                            cmd = clean_exec
                        else:
                            # User just called her name
                            _chat_session_active = True
                            set_engine_awake(True)
                            from engine.audio import speak
                            speak(get_active_greeting())
                            continue

                        _chat_session_active = True
                        set_engine_awake(True)

                        broadcast_state("thinking", f'Thinking: "{cmd}"', {"heard": cmd})
                        import threading
                        from engine.commands import process_command
                        threading.Thread(target=process_command, args=(cmd,), daemon=True).start()

                elif msg.get("type") == "toggle_mute":
                    mute = bool(msg.get("mute_speech", False))
                    from engine.audio import set_speech_muted
                    set_speech_muted(mute)
            except Exception as e:
                print(f"WS error: {e}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Mount frontend static files
if os.path.exists(frontend_dir):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dir, "assets")), name="assets")

    priya_dir = os.path.join(frontend_dir, "priya")
    priyansh_dir = os.path.join(frontend_dir, "priyansh")

    if os.path.exists(priya_dir):
        app.mount("/priya", StaticFiles(directory=priya_dir, html=False), name="priya")
    if os.path.exists(priyansh_dir):
        app.mount("/priyansh", StaticFiles(directory=priyansh_dir, html=False), name="priyansh")

    @app.get("/")
    async def serve_root():
        try:
            from engine.persona_manager import get_active_persona_id
            if get_active_persona_id() == "priyansh":
                return FileResponse(os.path.join(priyansh_dir, "priyansh.html"))
        except Exception:
            pass
        return FileResponse(os.path.join(priya_dir, "priya.html"))

    @app.get("/app.js")
    async def serve_app_js():
        return FileResponse(
            os.path.join(frontend_dir, "app.js"),
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
        )

    @app.get("/priya")
    @app.get("/priya/")
    async def serve_priya_route():
        return FileResponse(os.path.join(priya_dir, "priya.html"))

    @app.get("/priyansh")
    @app.get("/priyansh/")
    async def serve_priyansh_route():
        return FileResponse(os.path.join(priyansh_dir, "priyansh.html"))

    @app.get("/priya.html")
    async def serve_priya_html():
        return FileResponse(os.path.join(priya_dir, "priya.html"))

    @app.get("/priya.css")
    @app.get("/style.css")
    async def serve_priya_css():
        return FileResponse(os.path.join(priya_dir, "priya.css"))

    @app.get("/priyansh.html")
    async def serve_priyansh_html():
        return FileResponse(os.path.join(priyansh_dir, "priyansh.html"))

    @app.get("/priyansh.css")
    async def serve_priyansh_css():
        return FileResponse(os.path.join(priyansh_dir, "priyansh.css"))

def run_server_in_thread(port: int = None):
    """Starts FastAPI uvicorn server in a background daemon thread."""
    import uvicorn
    import threading

    from engine.orchestrator import set_state_callback, set_dialogue_callback
    from engine.persona_manager import register_persona_change_listener, get_active_persona_id
    from engine.audio import set_speech_callback

    set_state_callback(broadcast_state)
    set_dialogue_callback(broadcast_dialogue)
    register_persona_change_listener(broadcast_persona_change)

    def _sync_speech_handler(is_speaking: bool, text: str):
        if is_speaking and text:
            active_id = get_active_persona_id()
            broadcast_dialogue(active_id, text)

    set_speech_callback(_sync_speech_handler)

    p = port or SERVER_PORT
    config = uvicorn.Config(app, host=SERVER_HOST, port=p, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    return server


if __name__ == "__main__":
    import time
    import webbrowser
    from engine.orchestrator import start_priya

    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    print("=" * 60)
    print("  Priya AI — System Orchestrator & Cybernetic HUD")
    print(f"  User: {USER_NAME} | Project: Priya (AI_assistant)")
    print("=" * 60)

    # 1. Start Web Server in background thread
    display_host = "localhost" if SERVER_HOST in ["127.0.0.1", "0.0.0.0"] else SERVER_HOST
    print(f"\n[Priya HUD]: Launching FastAPI server on http://{display_host}:{SERVER_PORT} ...")
    server = run_server_in_thread(port=SERVER_PORT)
    time.sleep(1.0)

    # 2. Open Web HUD in browser
    try:
        webbrowser.open(f"http://localhost:{SERVER_PORT}")
    except Exception:
        pass

    # 3. Run voice assistant in foreground terminal
    try:
        start_priya()
    except KeyboardInterrupt:
        print("\n[Priya]: Shutting down gracefully. Goodbye!")
        sys.exit(0)

