# NEUMOTRON Engineering & Product Documentation

Welcome to the definitive architectural, product, and engineering blueprint for **Neumotron** — an autonomous, emotionally aware, proactive desktop & mobile AI assistant.

---

## 📚 Document Index

| Document | Purpose & Scope |
| :--- | :--- |
| **[00_PROJECT_CHARTER_AND_VISION.md](00_PROJECT_CHARTER_AND_VISION.md)** | Core vision, persona definition, realism tenets, proactive philosophy, and competitive differentiation. |
| **[01_PRD_PRODUCT_REQUIREMENTS_DOCUMENT.md](01_PRD_PRODUCT_REQUIREMENTS_DOCUMENT.md)** | Comprehensive PRD: user personas, epics, functional/non-functional specs, release milestones, and KPIs. |
| **[02_SRS_SOFTWARE_REQUIREMENTS_SPECIFICATION.md](02_SRS_SOFTWARE_REQUIREMENTS_SPECIFICATION.md)** | IEEE 830-style Software Requirements: external interfaces, exact data contracts, state machines, and system constraints. |
| **[03_SYSTEM_ARCHITECTURE_AND_TDD.md](03_SYSTEM_ARCHITECTURE_AND_TDD.md)** | Full technical design: FastAPI core, WebSocket event bus, Voice pipeline (VAD/STT/TTS), HTML/CSS/JS HUD frontend, and tool execution layer. |
| **[04_PROACTIVE_INTELLIGENCE_ENGINE.md](04_PROACTIVE_INTELLIGENCE_ENGINE.md)** | Deep specification of autonomous initiation: ambient heartbeat, interruption scoring, context awareness, and natural dialogue triggers. |
| **[05_MEMORY_AND_DATABASE_SCHEMA.md](05_MEMORY_AND_DATABASE_SCHEMA.md)** | Data models, relational SQLite/Postgres DDL, long-term episodic/semantic memory, vector embeddings, and audit trails. |
| **[06_SECURITY_SAFETY_AND_PERMISSIONS.md](06_SECURITY_SAFETY_AND_PERMISSIONS.md)** | Privilege rings (Ring 0–3), Human-in-the-Loop (HITL) guardrails, prompt injection defenses, sandboxed OS commands, and safe defaults. |
| **[07_MOBILE_AND_REMOTE_INTEGRATION_SPEC.md](07_MOBILE_AND_REMOTE_INTEGRATION_SPEC.md)** | Bridging Neumotron to Android/iOS: secure tunneling (Tailscale/mTLS), WebSocket telemetry, notification hooks, and remote PC dispatch. |
| **[08_JARVIS_CAPABILITIES_AND_ROADMAP.md](08_JARVIS_CAPABILITIES_AND_ROADMAP.md)** | Deep-dive lore breakdown of Tony Stark's J.A.R.V.I.S., comparison audit (Done vs Ocean Left), and engineering roadmap. |
| **[09_SECURITY_AUDIT_AND_PENETRATION_TESTING_GUIDE.md](09_SECURITY_AUDIT_AND_PENETRATION_TESTING_GUIDE.md)** | Definitive cybersecurity audit playbook: 7-pillar threat matrix, timing attack defenses, ReDoS mitigation, and PII scrubbing. |
| **[10_GITHUB_WORKFLOW_AND_AUTOMATION_GUIDE.md](10_GITHUB_WORKFLOW_AND_AUTOMATION_GUIDE.md)** | Automated Git & GitHub protocol: 1 Change = 1 Commit = 1 Push, conventional commit standards, and permission boundaries. |
| **[../SETUP_GUIDE.md](../SETUP_GUIDE.md)** | Comprehensive developer setup guide: prerequisites, virtual environments, PostgreSQL migrations, and launching `main.py`. |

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
