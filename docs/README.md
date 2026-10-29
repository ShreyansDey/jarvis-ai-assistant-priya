# NEUMOTRON Engineering & Product Documentation

Welcome to the definitive architectural, product, and engineering blueprint for **Neumotron** — an autonomous, emotionally aware, proactive desktop & mobile AI assistant.

---

## 📚 Document Index

| Document | Purpose & Scope |
| :--- | :--- |
| **[00_PROJECT_CHARTER_AND_VISION.md](file:///d:/Shaan/Shreyans%20Dey/PROJECTS/Neumotron/docs/00_PROJECT_CHARTER_AND_VISION.md)** | Core vision, persona definition, realism tenets, proactive philosophy, and competitive differentiation. |
| **[01_PRD_PRODUCT_REQUIREMENTS_DOCUMENT.md](file:///d:/Shaan/Shreyans%20Dey/PROJECTS/Neumotron/docs/01_PRD_PRODUCT_REQUIREMENTS_DOCUMENT.md)** | Comprehensive PRD: user personas, epics, functional/non-functional specs, release milestones, and KPIs. |
| **[02_SRS_SOFTWARE_REQUIREMENTS_SPECIFICATION.md](file:///d:/Shaan/Shreyans%20Dey/PROJECTS/Neumotron/docs/02_SRS_SOFTWARE_REQUIREMENTS_SPECIFICATION.md)** | IEEE 830-style Software Requirements: external interfaces, exact data contracts, state machines, and system constraints. |
| **[03_SYSTEM_ARCHITECTURE_AND_TDD.md](file:///d:/Shaan/Shreyans%20Dey/PROJECTS/Neumotron/docs/03_SYSTEM_ARCHITECTURE_AND_TDD.md)** | Full technical design: FastAPI core, WebSocket event bus, Voice pipeline (VAD/STT/TTS), HTML/CSS/JS HUD frontend, and tool execution layer. |
| **[04_PROACTIVE_INTELLIGENCE_ENGINE.md](file:///d:/Shaan/Shreyans%20Dey/PROJECTS/Neumotron/docs/04_PROACTIVE_INTELLIGENCE_ENGINE.md)** | Deep specification of autonomous initiation: ambient heartbeat, interruption scoring, context awareness, and natural dialogue triggers. |
| **[05_MEMORY_AND_DATABASE_SCHEMA.md](file:///d:/Shaan/Shreyans%20Dey/PROJECTS/Neumotron/docs/05_MEMORY_AND_DATABASE_SCHEMA.md)** | Data models, relational SQLite/Postgres DDL, long-term episodic/semantic memory, vector embeddings, and audit trails. |
| **[06_SECURITY_SAFETY_AND_PERMISSIONS.md](file:///d:/Shaan/Shreyans%20Dey/PROJECTS/Neumotron/docs/06_SECURITY_SAFETY_AND_PERMISSIONS.md)** | Privilege rings (Ring 0–3), Human-in-the-Loop (HITL) guardrails, prompt injection defenses, sandboxed OS commands, and safe defaults. |
| **[07_MOBILE_AND_REMOTE_INTEGRATION_SPEC.md](file:///d:/Shaan/Shreyans%20Dey/PROJECTS/Neumotron/docs/07_MOBILE_AND_REMOTE_INTEGRATION_SPEC.md)** | Bridging Neumotron to Android/iOS: secure tunneling (Tailscale/mTLS), WebSocket telemetry, notification hooks, and remote PC dispatch. |

---

## 🛠️ Technology Stack Reference

* **Core Engine**: Python 3.11+, `asyncio`, `FastAPI`, `Uvicorn`
* **Real-time Comms**: WebSockets (Bi-directional Audio, Telemetry, and Control RPC)
* **Frontend**: HTML5, Vanilla CSS3 (Futuristic Glassmorphic HUD), Vanilla JavaScript (ES6+), Web Audio API, Canvas API (Optional `pywebview` for frameless floating desktop HUD)
* **Speech Stack**:
  * Voice Activity Detection (VAD): Silero VAD
  * Speech-to-Text (STT): Faster-Whisper (Local) / Web Speech API (Browser Fallback)
  * Text-to-Speech (TTS): Edge-TTS / Kokoro / Coqui XTTS v2
* **Reasoning / LLM**: Gemini 1.5/2.0 Flash / Pro API (with fallback to local Ollama / LLaMA 3.3)
* **Storage & Memory**: SQLite (WAL mode) / PostgreSQL + pgvector / ChromaDB
* **OS Automation**: `pywin32`, `psutil`, `pyautogui`, `subprocess`
* **Networking & Mobile**: Tailscale Mesh VPN / PWA / Telegram Bot Gateway
