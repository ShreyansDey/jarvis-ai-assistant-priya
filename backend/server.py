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
                    "mood": mood.get("mood", "caring")
                })
        except Exception:
            pass
        await asyncio.sleep(2)

@asynccontextmanager
async def lifespan(app: FastAPI):
    worker_task = asyncio.create_task(metrics_worker())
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
    """Executes a text command from the Web UI."""
    cmd = req.command.strip()
    if not cmd:
        return {"status": "error", "reply": "Empty command"}

    # Process via autonomous intent router
    from engine.apis import dispatch_autonomous_intent, ask_gemini
    intent = dispatch_autonomous_intent(cmd)
    speech = intent.get("speech") or ask_gemini(cmd)

    return {
        "status": "success",
        "action": intent.get("action", "chat"),
        "reply": speech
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
                if msg.get("type") == "user_command":
                    cmd = msg.get("command", "")
                    from engine.apis import dispatch_autonomous_intent, ask_gemini
                    intent = dispatch_autonomous_intent(cmd)
                    speech = intent.get("speech") or ask_gemini(cmd)

                    await websocket.send_text(json.dumps({
                        "type": "ai_message",
                        "text": speech
                    }))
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

