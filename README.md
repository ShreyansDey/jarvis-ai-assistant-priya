# Priya — Autonomous AI Desktop Companion & System Orchestrator

[![Status](https://img.shields.io/badge/Status-Active%20Development-blue.svg)](#)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-336791.svg?logo=postgresql&logoColor=white)](#)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg?logo=fastapi&logoColor=white)](#)

> **Priya** is a hyper-personalized, emotionally intelligent, proactive AI desktop companion and autonomous system orchestrator designed for Windows 11. Unlike conventional passive voice assistants, Priya possesses situational awareness, developer agency, contextual memory, and a real-time glassmorphic Web HUD interface.

---

## 🌟 Core Pillars & Capabilities

### 1. 🎙️ Natural Human Vocal Intelligence
* Powered by **Microsoft Azure Neural Voice Engine** (`en-IN-NeerjaNeural`).
* Lifelike cadence, natural breathing, micro-pauses, and authentic conversational warmth with zero robotic artifacting.
* Dual-mode audio pipeline with automatic Bluetooth headset arbitration and persistent follow-up conversational windows.

### 2. 🧠 Multi-Provider Resilient LLM Brain
* Primary brain powered by **Google Gemini 2.5 Flash-Lite** with structured JSON output and intent classification.
* Automatic high-availability failover to **Groq Cloud** (`openai/gpt-oss-120b` and `qwen/qwen3.8-27b`) during connection hitches or latency spikes.
* Universal multilingual understanding across **English, Hindi, and Bengali**.

### 3. 🖥️ Cybernetic Glassmorphic Web HUD Interface
* Unified **HTML5 / CSS3 / Vanilla JS** dark-mode HUD served via **FastAPI** (`http://localhost:8000`).
* **Persistent Bi-Directional WebSocket**: Live dialogue bubbles, real-time speech state sync, and animated avatar modes (*Idle, Listening, Thinking, Speaking, Alert*).
* **Live Telemetry & Diagnostics**: Real-time CPU, RAM, and hardware metrics broadcast every 2 seconds.
* **Interactive Mic & Mute Controls**: One-click audio input with optional silent mode toggle.

### 4. 💖 Dynamic Emotional State & Mood Engine
* PostgreSQL-backed emotional telemetry tracking **Affection** (0-100) and **Patience** (0-100).
* Six distinct personality states: *Caring, Playful, Professional, Sarcastic, Flirty, and Cranky*.
* Context-sensitive mood triggers that adapt Priya's tone, pacing, and dialogue to Shreyans's workload and interactions.

### 5. 🛡️ Proactive Companion & Syntax Sentinel
* **Active Screen & Editor Watcher**: Background sentinel monitoring open VS Code / IDE files for syntax errors using Python's AST compiler.
* **Contextual Roasting & Banter**: Priya observes active window titles (YouTube, Reddit, Chess, Coding) and delivers witty, affectionate commentary when you take breaks or get stuck.
* **Spontaneous Check-ins**: Non-intrusive alerts when you are idle or away from your desk.

### 6. 🔧 Agentic Code Repair & Atomic Revert Engine
* **Autonomous Error Diagnosis**: Prioritizes active screen files, live workspace files, and clipboard snippets.
* **One-Click Autonomous Fix**: Say *"Priya fix it"* to let Priya create an atomic shadow backup, repair syntax errors, and validate with AST before saving.
* **Instant Rollback / Undo**: Say *"Priya, revert"* or *"undo"* to instantly restore the exact pre-edit snapshot from `.priya_undo/`.

### 7. 🕵️‍♂️ Confidential Ghost Mode Social Media Reader
* **Zero Read Receipts / No Blue Ticks**: Reads unread messages from WhatsApp Desktop, WhatsApp Web, and Instagram Direct via Windows accessibility nodes (UIAutomation) and tab indicators.
* **STRICTLY Never Clicks or Focuses**: Chat conversations are never opened, keeping your status completely unread for the sender.
* **100% Confidential**: Zero third-party cloud uploads; all message previews are handled in-memory.

### 8. 🔍 OSINT Digital Footprint Sentinel & Background Tasks
* **Developer Footprint Scanner**: Audits public developer footprints across GitHub, CodeChef, HackerRank, Dev.to, LeetCode, Gravatar, and Reddit.
* **Asynchronous Task Worker**: Dispatches long-running background investigations with upfront time estimates and proactive voice callbacks upon completion.

### 9. 🗄️ PostgreSQL Episodic & Semantic Memory
* Enterprise PostgreSQL architecture (`priya_db`) with relational migrations (`001_initial_schema.sql`, `002_mood_tracker.sql`).
* Long-term memory extraction retaining personal preferences, relationships, college routines, and coding milestones.

---

## 📁 Architecture Overview

```text
AI_assistant/
│
├── backend/                   # Python Core Engine & Services
│   ├── engine/                # Core assistant intelligence
│   │   ├── apis.py            # Gemini & Groq multi-provider integration
│   │   ├── audio.py           # Azure Neural TTS & STT voice pipeline
│   │   ├── background_tasks.py# Async background job dispatcher
│   │   ├── commands.py        # Central intent & system command routing
│   │   ├── memory.py          # PostgreSQL episodic memory interface
│   │   ├── mood.py            # Emotional state & affection tracker
│   │   ├── orchestrator.py    # Voice loop, standby arbiter & bypass filter
│   │   ├── proactive_companion.py # Syntax sentinel & proactive companion
│   │   ├── project_architect.py # Autonomous multi-file project generator
│   │   ├── revert_manager.py  # Atomic snapshot & rollback engine (.priya_undo)
│   │   └── system.py          # Windows OS automation & process supervision
│   ├── libraries/             # Specialized capabilities
│   │   ├── activity_tracker.py# Privacy-safe foreground app & focus timeline
│   │   ├── android_bridge.py  # Android USB/Wi-Fi ADB battery, notifications & dialer
│   │   ├── clipboard.py       # Windows clipboard reader/writer & 20-item history
│   │   ├── code_runner.py     # Multi-language C/C++/Java/Python runner
│   │   ├── dsa_helper.py      # DSA solver, visualizer & LaTeX formatter
│   │   ├── ghost_notifications.py # WhatsApp & Instagram Ghost Mode reader
│   │   ├── git_officer.py     # Automated Git status, branch & gated commit helper
│   │   ├── hotkey_listener.py # System-wide Ctrl+Shift+Space quick-summon hotkey
│   │   ├── mcp_bridge.py      # Stdio JSON-RPC 2.0 MCP tool bridge
│   │   ├── media_control.py   # Media playback & YouTube audio streaming
│   │   ├── network_sentinel.py# Wi-Fi, IP, ARP & local port diagnostics
│   │   ├── osint.py           # Digital footprint & email breach sentinel
│   │   ├── protocols.py       # Tactical protocols & Stark Authorization Override
│   │   ├── sitelibrary.py     # Desktop application & site registries
│   │   ├── timers.py          # Voice-activated countdown timers & reminders
│   │   └── web_research.py    # Open-web search, dossier compiler & Google dorks
│   ├── migrations/            # PostgreSQL database schemas
│   │   ├── 001_initial_schema.sql
│   │   └── 002_mood_tracker.sql
│   └── server.py              # FastAPI server & WebSocket HUD hub
│
├── frontend/                  # Glassmorphic Web HUD interface
│   ├── assets/                # Avatar animations & audio cues
│   ├── index.html             # HUD layout & metric widgets
│   ├── style.css              # Cybernetic glassmorphic design system
│   └── app.js                 # WebSocket client, metric sync & voice UI
│
├── main.py                    # Unified application startup script
└── requirements.txt           # Python dependencies
```

---

## 🚀 Getting Started

### Prerequisites
1. **Python 3.11+**
2. **PostgreSQL 15+** running locally with database `priya_db`.
3. Valid API Keys in `.env`:
   - `GEMINI_API_KEY`
   - `GROQ_API_KEY` (optional, for failover)
   - `AZURE_SPEECH_KEY` & `AZURE_SPEECH_REGION` (optional, for Azure Neural TTS)

### Installation & Launch
> [!TIP]
> For the comprehensive step-by-step installation, PostgreSQL setup, and troubleshooting guide, please refer to **[SETUP_GUIDE.md](SETUP_GUIDE.md)**.

```powershell
# 1. Activate virtual environment
.venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create .env configuration from template
copy .env.example .env

# 4. Run PostgreSQL migrations
python backend/migrations/run_migrations.py

# 5. Launch Unified Assistant & Cybernetic Web HUD
python main.py
```
Priya will automatically start the background server, open **`http://localhost:8000`** in your default browser, and engage the voice engine in your terminal.

---

## 👤 Author
* **Shreyans Dey** (*Shaan / Boss*) — *Architect & Lead Developer*
