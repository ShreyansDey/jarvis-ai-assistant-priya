# 03. System Architecture & Technical Design Document (TDD)

---

## 1. Monorepo Repository Structure

The recommended repository layout organizes backend services, tools, frontend HUD, and shared protocols cleanly:

```text
Neumotron/
│
├── docs/                               # Comprehensive Engineering Documentation
│   ├── README.md
│   ├── 00_PROJECT_CHARTER_AND_VISION.md
│   ├── 01_PRD_PRODUCT_REQUIREMENTS_DOCUMENT.md
│   ├── 02_SRS_SOFTWARE_REQUIREMENTS_SPECIFICATION.md
│   ├── 03_SYSTEM_ARCHITECTURE_AND_TDD.md
│   ├── 04_PROACTIVE_INTELLIGENCE_ENGINE.md
│   ├── 05_MEMORY_AND_DATABASE_SCHEMA.md
│   ├── 06_SECURITY_SAFETY_AND_PERMISSIONS.md
│   └── 07_MOBILE_AND_REMOTE_INTEGRATION_SPEC.md
│
├── backend/                            # Python Core Engine
│   ├── app/
│   │   ├── main.py                     # FastAPI application entry point
│   │   ├── config.py                   # Environment & settings loader
│   │   │
│   │   ├── audio/                      # Audio I/O & Voice Pipeline
│   │   │   ├── capture.py              # Microphone stream reader (sounddevice/PyAudio)
│   │   │   ├── vad.py                  # Silero VAD detector & speech segmentation
│   │   │   ├── stt.py                  # Faster-Whisper local / Cloud STT interface
│   │   │   └── tts.py                  # Edge-TTS / Kokoro streaming speech synthesizer
│   │   │
│   │   ├── brain/                      # LLM & Reasoning Hub
│   │   │   ├── agent.py                # Core conversational loop & context manager
│   │   │   ├── prompts.py              # System persona, instructions, few-shot prompts
│   │   │   └── tool_registry.py        # Dynamic @tool decorator and dispatcher
│   │   │
│   │   ├── proactive/                  # Autonomous Initiative Engine
│   │   │   ├── heartbeat.py            # Async background evaluation loop
│   │   │   ├── triggers.py             # Event definitions (time, system, idle, health)
│   │   │   └── arbiter.py              # Interruption cost and quiet-mode calculator
│   │   │
│   │   ├── tools/                      # Operating System Agency Modules
│   │   │   ├── os_system.py            # App launcher, process monitoring, hardware stats
│   │   │   ├── filesystem.py           # File search, read, write, organize
│   │   │   └── browser.py              # Web search, link fetching, scrapers
│   │   │
│   │   ├── memory/                     # Memory & Persistence
│   │   │   ├── db.py                   # SQLite connection with WAL mode
│   │   │   ├── models.py               # SQLAlchemy / SQLModel schema definitions
│   │   │   └── semantic_memory.py      # Vector store / episodic knowledge search
│   │   │
│   │   └── api/                        # Network & Protocols
│   │       ├── routes_telemetry.py     # System telemetry REST endpoints
│   │       ├── routes_tools.py         # Direct tool execution endpoints
│   │       └── websocket_server.py     # Bi-directional HUD & Audio streaming WebSocket
│   │
│   ├── tests/                          # Automated backend unit & integration tests
│   ├── requirements.txt                # Python package dependencies
│   └── run_backend.py                  # CLI runner script
│
├── frontend/                           # HTML5, CSS3, & Vanilla JavaScript HUD Interface
│   ├── index.html                      # Single-page HUD structure (Core, Telemetry, Chat Feed, Modals)
│   ├── css/
│   │   ├── style.css                   # Core glassmorphic neon design system
│   │   └── animations.css              # Keyframes for pulsing holographic orb & glowing gauges
│   ├── js/
│   │   ├── app.js                      # Main UI controller & state coordinator
│   │   ├── websocket.js                # Auto-reconnecting WebSocket client
│   │   ├── visualizer.js               # Web Audio API AnalyserNode & 60 FPS Canvas orb renderer
│   │   └── telemetry.js                # Hardware gauge and HUD telemetry animator
│   └── assets/                         # Sound effects (chimes, alerts) & icons
│
└── scripts/                            # Operational & deployment helper scripts
    ├── start_all.ps1                   # One-click startup for Backend + Frontend
    └── test_audio_loop.py              # Headless audio latency benchmark script
```

---

## 2. Core Subsystem Architecture

### 2.1 The Asynchronous Audio Pipeline

```text
Microphone Stream (16kHz Mono)
       │
       ▼
 [ Silero VAD ] ──────(Probability < 0.65)───────► Discard / Ambient Baseline
       │ (Speech Detected > 200ms)
       ▼
  Audio Buffer Accumulator
       │
       ▼ (Silence > 800ms)
 [ Faster-Whisper ] ──► Emits Raw User Transcript
       │
       ▼
  Broadcast to WebSocket Clients: {"type": "TRANSCRIPT_USER", "text": "..."}
```

#### Audio Synthesis Streaming

```text
  LLM Emits Token Stream
       │
       ▼
 [ Sentence Boundary Chunker ]  (e.g., "Checking your CPU usage now.")
       │
       ▼
 [ Edge-TTS Synthesizer ]
       │
       ▼ (Binary Audio Frame: MP3 / Raw PCM)
  WebSocket Pipeline ──► Browser Web Audio API AudioBufferSourceNode ──► Speakers
```

---

### 2.2 The Cognitive Brain & Tool Dispatcher

```python
# Conceptual Architecture of the Tool Dispatcher
class ToolRegistry:
    def __init__(self):
        self._tools = {}
        self._schemas = []

    def register(self, name: str, description: str, parameters: dict, permission_ring: int = 1):
        def decorator(func):
            self._tools[name] = {
                "func": func,
                "permission_ring": permission_ring
            }
            self._schemas.append({
                "name": name,
                "description": description,
                "parameters": parameters
            })
            return func
        return decorator

    async def execute(self, tool_name: str, arguments: dict, user_approved: bool = False):
        tool = self._tools.get(tool_name)
        if not tool:
            raise ValueError(f"Tool {tool_name} not registered")
        
        # Check security privilege level
        if tool["permission_ring"] >= 2 and not user_approved:
            return {"status": "NEEDS_APPROVAL", "tool": tool_name, "args": arguments}
        
        return await tool["func"](**arguments)
```

---

### 2.3 Bi-directional WebSocket Protocol Specification

The WebSocket server operates at `ws://127.0.0.1:8000/ws/stream`. It supports multiplexed JSON frames and binary audio buffers.

#### Client-to-Server Messages

| Event Type | Payload | Description |
| :--- | :--- | :--- |
| `PING` | `{}` | Heartbeat keepalive |
| `USER_TEXT_INPUT` | `{"text": "Search my downloads for receipts"}` | Manual chat fallback |
| `APPROVE_ACTION` | `{"action_id": "uuid-1234", "approved": true}` | Human confirmation of high-privilege tool |
| `INTERRUPT` | `{}` | Force stop speaking immediately |

#### Server-to-Client Messages

| Event Type | Payload | Description |
| :--- | :--- | :--- |
| `STATE_CHANGE` | `{"state": "LISTENING"}` | Updates HUD core visual state |
| `TRANSCRIPT_USER` | `{"text": "...", "is_final": true}` | Streaming transcription of user voice |
| `TRANSCRIPT_AGENT` | `{"text": "...", "chunk": "..."}` | Streaming textual output of assistant |
| `AUDIO_CHUNK` | `ArrayBuffer / Binary Payload` | Raw audio bytes for direct speaker playback |
| `TELEMETRY_UPDATE` | `{"cpu": 24.5, "ram": 48.2, "battery": 92}` | Live system monitoring data |
| `PROACTIVE_PROMPT` | `{"id": "...", "message": "...", "urgency": "NORMAL"}` | Autonomous unprompted message |
| `ACTION_REQUEST` | `{"action_id": "...", "tool": "delete_file", "details": {...}}` | Trigger confirmation modal |

---

## 3. End-to-End Sequence Workflows

### 3.1 Reactive Voice Command Workflow

```text
User          Microphone/VAD       Backend Engine           LLM (Gemini)      HTML/CSS/JS HUD
 │                  │                    │                       │                   │
 ├─ [Speaks] ──────►│                    │                       │                   │
 │                  ├─ VAD Speech Start ─► State: LISTENING ─────┼──────────────────►│ (Glow Yellow)
 │                  │                    │                       │                   │
 ├─ [Silence] ─────►│                    │                       │                   │
 │                  ├─ VAD Speech End ──► State: THINKING ───────┼──────────────────►│ (Spin Cyan)
 │                  │                    │                       │                   │
 │                  │                    ├─ Prompt + Memories ──►│                   │
 │                  │                    │                       │                   │
 │                  │                    │◄─ Tool Call: get_ram ─┤                   │
 │                  │                    ├─ Execute psutil ──────┤                   │
 │                  │                    ├─ Return Tool Result ─►│                   │
 │                  │                    │                       │                   │
 │                  │                    │◄─ Final Text Stream ──┤                   │
 │                  │                    ├─ State: SPEAKING ─────┼──────────────────►│ (Pulsing Violet)
 │                  │                    ├─ Stream Audio Chunks ─┼──────────────────►│ (Plays Audio)
 │◄─ [Hears Voice] ─┴────────────────────┴───────────────────────┴───────────────────┴─ (Audio Wave)
```

### 3.2 Proactive Autonomous Initiation Workflow

```text
Hardware/Clock        Proactive Heartbeat         Interruption Arbiter        LLM Brain         Audio & HUD
     │                         │                           │                      │                  │
     ├─ [Time: 11:30 PM] ─────►│                           │                      │                  │
     │                         ├─ Evaluate State ─────────►│                      │                  │
     │                         │  * User active 4h? Yes    │                      │                  │
     │                         │  * Fullscreen Game? No    │                      │                  │
     │                         │  * Mic silent? Yes        │                      │                  │
     │                         │                           │                      │                  │
     │                         │◄─ Cost: 0.15 (Permitted) ─┤                      │                  │
     │                         │                                                  │                  │
     │                         ├─ Formulate Prompt ("Late night break reminder") ─►│                  │
     │                         │                                                  │                  │
     │                         │◄─ "Hey Shreyans, it's 11:30..." ─────────────────┤                  │
     │                         │                                                                     │
     │                         ├─ Dispatch Speech Chunks ───────────────────────────────────────────►│ (Speaks Gently)
```

---

## 4. Key Performance Optimizations

1. **Sentence-Boundary Pipelining**: Rather than waiting for the entire LLM response (which might take 2–3 seconds), synthesize and stream the first sentence as soon as its punctuation delimiter (`.`) is output. This cuts perceived voice latency to **under 600ms**.
2. **Local Silero VAD In-Memory**: Running Silero VAD via ONNX runtime consumes less than 1% CPU on modern hardware, preventing wasteful network traffic or unnecessary API calls.
3. **Async Non-Blocking Tool Operations**: All file operations and telemetry reads utilize non-blocking `asyncio` threads (`asyncio.to_thread`) to ensure the main event loop never lags or drops audio packets.
