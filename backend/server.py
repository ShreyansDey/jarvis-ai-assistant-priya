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

@asynccontextmanager
async def lifespan(app: FastAPI):
    global server_loop
    server_loop = asyncio.get_running_loop()
    worker_task = asyncio.create_task(metrics_worker())

    # Wire voice & speech callbacks to frontend WebSocket
    def on_voice_state(mode, caption, metadata=None):
        if manager.active_connections and server_loop and server_loop.is_running():
            asyncio.run_coroutine_threadsafe(
                manager.broadcast({
                    "type": "state_change",
                    "mode": mode,
                    "caption": caption,
                    "metadata": metadata or {}
                }),
                server_loop
            )

    import threading
    from engine.orchestrator import set_state_callback, start_priya
    from engine.audio import set_speech_callback

    set_state_callback(on_voice_state)
    set_speech_callback(lambda is_speaking, text: on_voice_state(
        "speaking" if is_speaking else "idle",
        f"Priya: {text}" if is_speaking else "Standing by. Say 'Hey Priya' to speak."
    ))

    # Launch Priya's microphone voice listening loop in background daemon thread
    voice_thread = threading.Thread(target=start_priya, daemon=True)
    voice_thread.start()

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
    return {
        "mood": get_current_mood(),
        "cpu": psutil.cpu_percent(),
        "ram": psutil.virtual_memory().percent,
        "memories": recall_memories(limit=5)
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                if msg.get("type") == "wake_up":
                    import threading
                    from engine.audio import speak
                    threading.Thread(target=speak, args=("I'm listening! What can I orchestrate for you?",), daemon=True).start()
                elif msg.get("type") == "user_command":
                    cmd = msg.get("command", "")
                    if cmd:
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

if __name__ == "__main__":
    import uvicorn
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    print("\n[Priya HUD]: Launching FastAPI server on http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)

