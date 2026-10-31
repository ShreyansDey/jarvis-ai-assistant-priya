"""
Priya Unified FastAPI Web & WebSocket Server
Connects the HTML5/CSS3 frontend HUD to the Python engine core and PostgreSQL memory.
"""
import os
import sys
import json
import asyncio
from typing import List
from contextlib import asynccontextmanager
import psutil
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

# Ensure backend root and project root are in sys.path
backend_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(backend_dir)
for p in (backend_dir, project_root):
    if p not in sys.path:
        sys.path.insert(0, p)

from engine.commands import process_command
from engine.mood import get_current_mood
from engine.memory import recall_memories

# WebSocket Connection Manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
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
                    "mood_reason": mood.get("mood_reason", "Ready to assist Shreyans.")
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

@asynccontextmanager
async def lifespan(app: FastAPI):
    global server_loop
    server_loop = asyncio.get_running_loop()
    worker_task = asyncio.create_task(metrics_worker())

    from engine.orchestrator import set_state_callback
    from engine.audio import set_speech_callback

    set_state_callback(broadcast_state)
    set_speech_callback(lambda is_speaking, text: broadcast_state(
        "speaking" if is_speaking else "idle",
        f"Priya: {text}" if is_speaking else "Standing by. Say 'Hey Priya' to speak.",
        {"speaking": is_speaking, "text": text}
    ))

    yield
    worker_task.cancel()

app = FastAPI(title="Priya AI Assistant HUD Server", lifespan=lifespan)

# Allow CORS for local dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

frontend_dir = os.path.join(project_root, "frontend")

# Command Request Schema
class CommandRequest(BaseModel):
    command: str

@app.post("/api/command")
async def execute_command(req: CommandRequest):
    """Executes a command and speaks response aloud."""
    cmd = req.command.strip()
    if not cmd:
        return {"status": "error", "reply": "Empty command"}

    broadcast_state("thinking", f'Thinking: "{cmd}"', {"heard": cmd})
    import threading
    from engine.commands import process_command
    threading.Thread(target=process_command, args=(cmd,), daemon=True).start()

    return {
        "status": "success",
        "command": cmd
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
    await manager.connect(websocket)
    try:
        # Immediately sync current status & memory to newly connected client
        mood = get_current_mood()
        await websocket.send_text(json.dumps({
            "type": "state_change",
            "mode": "idle",
            "caption": "Standing by. Say 'Hey Priya' to speak."
        }))
        await websocket.send_text(json.dumps({
            "type": "metrics",
            "cpu": psutil.cpu_percent(),
            "ram": psutil.virtual_memory().percent,
            "affection": mood.get("affection", 50),
            "patience": mood.get("patience", 85),
            "mood": mood.get("mood", "caring"),
            "mood_reason": mood.get("reason") or mood.get("mood_reason") or "Ready to assist Shreyans."
        }))

        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                if msg.get("type") == "wake_up":
                    import threading
                    from engine.audio import speak, get_microphone
                    from engine.commands import process_command
                    import speech_recognition as sr

                    def listen_and_process():
                        speak("I'm listening! What can I do for you?")
                        broadcast_state("listening", "Listening to your voice...")
                        r = sr.Recognizer()
                        r.dynamic_energy_threshold = True
                        try:
                            with get_microphone() as source:
                                r.adjust_for_ambient_noise(source, duration=0.5)
                                audio = r.listen(source, timeout=8, phrase_time_limit=10)
                                broadcast_state("thinking", "Processing speech...")
                                text = r.recognize_google(audio).lower()
                                broadcast_state("thinking", f'Heard: "{text}"', {"heard": text})
                                process_command(text)
                        except Exception as e:
                            print(f"Mic error: {e}")
                            broadcast_state("idle", 'Say "Hey Priya" to speak.')

                    threading.Thread(target=listen_and_process, daemon=True).start()

                elif msg.get("type") == "user_command":
                    cmd = msg.get("command", "").strip()
                    if cmd:
                        broadcast_state("thinking", f'Thinking: "{cmd}"', {"heard": cmd})
                        import threading
                        from engine.commands import process_command
                        threading.Thread(target=process_command, args=(cmd,), daemon=True).start()
            except Exception as e:
                print(f"WS error: {e}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# Mount frontend static files
if os.path.exists(frontend_dir):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dir, "assets")), name="assets")

    @app.get("/")
    async def serve_index():
        return FileResponse(os.path.join(frontend_dir, "index.html"))

    @app.get("/style.css")
    async def serve_css():
        return FileResponse(os.path.join(frontend_dir, "style.css"))

    @app.get("/app.js")
    async def serve_js():
        return FileResponse(os.path.join(frontend_dir, "app.js"))


def run_server_in_thread(port: int = 8000):
    """Starts FastAPI uvicorn server in a background daemon thread."""
    import uvicorn
    import threading
    config = uvicorn.Config(app, host="0.0.0.0", port=port, log_level="warning")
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
    print("  Creator: Shreyans Dey | Project: Priya (AI_assistant)")
    print("=" * 60)

    # 1. Start Web Server in background thread
    print("\n[Priya HUD]: Launching FastAPI server on http://localhost:8000 ...")
    server = run_server_in_thread(port=8000)
    time.sleep(1.2)

    # 2. Open Web HUD in browser
    try:
        webbrowser.open("http://localhost:8000")
    except Exception:
        pass

    # 3. Run voice assistant in foreground terminal
    try:
        start_priya()
    except KeyboardInterrupt:
        print("\n[Priya]: Shutting down gracefully. Goodbye!")
        sys.exit(0)

