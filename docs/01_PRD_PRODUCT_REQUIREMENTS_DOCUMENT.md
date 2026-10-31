# 01. Product Requirements Document (PRD)

**Project Name:** Neumotron  
**Product Owner:** Shreyans Dey  
**Status:** In Architecture & Design  
**Target Platform:** Windows 10/11 (Primary Host), Cross-Platform Web HUD, Android/iOS (Companion Remote)  

---

## 1. Problem Statement

Existing digital assistants (Siri, Alexa, Google Assistant) and chat interfaces (ChatGPT, Claude) suffer from critical limitations:

1. **Dormant Nature**: They require manual summoning via wake word or button click. They do not possess situational awareness or the agency to speak unprompted.
2. **Zero Native System Integration**: Web chat interfaces cannot read a file on your disk, kill a frozen process, check your GPU temperatures, or organize your Downloads folder.
3. **Rigid Scripted Personalities**: They lack authentic conversational spontaneity, empathy, emotional cadence, and long-term memory about the user’s projects and emotional state.

**Opportunity:** Neumotron bridges the gap between state-of-the-art LLMs, real-time audio streaming, native OS hooks, and ambient proactive intelligence to deliver an authentically realistic, autonomous AI companion.

---

## 2. User Persona

### Primary Persona: Shreyans (The Creator & Power Developer)

* **Profile**: Full-stack developer, multilingual programmer (C, C++, Java, Python, JavaScript, React).
* **Environment**: Multi-monitor desktop setup, heavy multitasking, long coding sessions, diverse projects.
* **Needs**:
  * An intelligent companion who watches over system health, reminds him to rest or hydrate, organizes project environments, and helps brainstorm solutions.
  * Real-time conversation without having to switch windows or press keys.
  * Deep local PC control (execute scripts, inspect databases, manage files, open IDEs).
  * Remote mobile access to his PC when away from the desk.

---

## 3. Product Goals & Success Metrics

| Goal | Metric | Target |
| :--- | :--- | :--- |
| **Ultra-Low Voice Latency** | Speech-to-Ear Latency (User ends speech -> First audio packet plays) | < 800ms |
| **Conversational Realism** | Natural Turn-Taking & User Interruption Detection (Barge-in) | Immediate cut-off (<150ms) |
| **Proactive Precision** | Positive user reception of unprompted speech/notifications | > 85% approval |
| **System Reliability** | 24/7 background uptime without memory leak or CPU runaway | < 3% Idle CPU, < 400MB Idle RAM |
| **Deep PC Agency** | Success rate of OS tool execution (files, processes, apps) | > 98% execution accuracy |

---

## 4. Feature Epics & Functional Requirements

### Epic 1: Ambient Multimodal Audio Pipeline

* **REQ-1.1: Continuous Voice Activity Detection (VAD)**:
  * Silero VAD runs on a lightweight background audio stream.
  * Accurately distinguishes human speech from background keyboard clicks, music, and ambient noise without keeping microphones continuously streaming to cloud APIs.
* **REQ-1.2: Streaming Speech-to-Text (STT)**:
  * Uses Faster-Whisper (locally accelerated via CUDA/CPU) or browser Web Speech API fallback.
  * Real-time interim transcription displayed on HUD.
* **REQ-1.3: Low-Latency Neural Text-to-Speech (TTS)**:
  * Streams audio chunks via WebSockets as the LLM produces tokens (Sentence-level audio streaming).
  * High-fidelity emotional female neural voice (Edge-TTS / Coqui XTTS / Kokoro).
* **REQ-1.4: Real-time Barge-in (Interruption Handling)**:
  * If the user speaks while Neumotron is talking, Neumotron instantly silences her audio output (<150ms) and switches into listening mode.

### Epic 2: Proactive Cognitive Engine

* **REQ-2.1: Ambient Background Heartbeat**:
  * An asynchronous internal loop running every 30–60 seconds evaluating environmental state vectors.
* **REQ-2.2: Context Vector Inputs**:
  * Time of day & Circadian rhythm (morning greetings, late-night sleep reminders).
  * System metrics (CPU/RAM spikes, battery status, disk space warnings).
  * User activity state (Active typing, prolonged mouse movement, idle for 45 mins, video playback detected).
  * Scheduled reminders and calendar triggers.
* **REQ-2.3: Interruption & Speaking Arbiter**:
  * Evaluates `Interruption_Cost`: Suppresses speech if user is in Fullscreen (gaming/movies), active in high-focus applications (e.g., intense coding), or during defined "Focus Mode" windows.
  * Uses tiered notification: **Silent HUD Toast** vs **Subtle Audio Chime** vs **Full Vocal Initiation**.
* **REQ-2.4: Spontaneous Conversation Engine**:
  * Generates brief, organic remarks (e.g., *"Shreyans, you’ve been debugging for two hours. Want me to pull up the stack trace or should we take a 5-minute breather?"*).

### Epic 3: Deep Operating System Agency & Automation

* **REQ-3.1: File System Exploration & Management**:
  * Safe file searching, reading, creating, moving, and organizing (e.g., sorting messy `Downloads` into categorized folders).
* **REQ-3.2: Process & Hardware Telemetry**:
  * Reading real-time CPU, RAM, GPU, battery, network throughput via `psutil`.
  * Ability to list processes, identify resource hogs, and terminate unresponsive tasks upon authorization.
* **REQ-3.3: Application Control & Shell Execution**:
  * Launching installed applications (VS Code, Chrome, Spotify, Steam) via Windows URI schemes and paths.
  * Executing shell scripts/PowerShell commands in a controlled sandbox.
* **REQ-3.4: Automation Macros**:
  * Automating keyboard/mouse inputs via `pyautogui` for apps lacking programmatic APIs.

### Epic 4: Persistent Memory & Relational Knowledge Graph

* **REQ-4.1: Short-Term Working Memory**:
  * Sliding window of recent conversational turns maintained in-memory and synced to SQLite.
* **REQ-4.2: Long-Term Semantic & Episodic Memory**:
  * Extracts persistent facts about the user (preferences, projects, family, habits, likes/dislikes) and stores them in structured tables and vector embeddings.
* **REQ-4.3: Memory Retrieval & Context Injection**:
  * Dynamically queries relevant memories when answering queries or crafting proactive statements.

### Epic 5: Futuristic Desktop HUD (HTML5, CSS3, & Vanilla JS)

* **REQ-5.1: High-Tech Glassmorphic Aesthetics**:
  * Sleek dark mode, glowing neon accents (cyan/violet/amber), micro-animations, transparent backdrop option.
* **REQ-5.2: Live Waveform & Core Visualizer**:
  * Real-time Web Audio API particle or circular waveform responding dynamically to both Priya's voice and the user's voice.
* **REQ-5.3: System Telemetry Widget**:
  * Live gauges for CPU, RAM, Network, Battery, and AI Cognitive Status (Idle, Listening, Thinking, Speaking, Acting).
* **REQ-5.4: Interactive Terminal & Action Log**:
  * Live feed displaying tools executed, files modified, and background thoughts.

### Epic 6: Mobile Companion & Remote Gateway

* **REQ-6.1: Secure Remote Communication**:
  * Connects mobile devices to the host PC backend via Tailscale mesh VPN or encrypted WebSockets.
* **REQ-6.2: Remote Control & Monitoring**:
  * View PC telemetry from the phone; trigger sleep, lock, shutdown, or run specific scripts.
* **REQ-6.3: Mobile Voice & Chat Interface**:
  * Responsive Progressive Web App (PWA) or Telegram Bot interface allowing conversation with Priya on the go.

### Epic 7: Universal World Agency & Web Intelligence ("Do Anything" Engine)

* **REQ-7.1: Autonomous Web Browsing & Interaction**:
  * Headless browser automation (Playwright/Selenium) capable of navigating websites, booking tickets, ordering items, filling complex forms, and retrieving dynamic information.
* **REQ-7.2: Universal Web & Deep Research Agent**:
  * Multi-source fact verification, technical documentation scraping, academic paper summarization, and market comparison.
* **REQ-7.3: Ecosystem Integration**:
  * Native integrations for Gmail, Google Calendar, Notion, WhatsApp/Telegram, GitHub, Spotify, and Discord.

### Epic 8: Autonomous Multi-Modal Software Engineering & Self-Healing Sentinel

* **REQ-8.1: Live AST + Gemini Semantic Code Sentinel**:
  * Instant sub-30ms workspace scanning catching any Python syntax or semantic error in real-time.
* **REQ-8.2: Autonomous One-Shot Bug Repair ("Priya, fix it")**:
  * Real-time AST-validated code synthesis repairing syntax typos, indentation, missing structures, and logic bugs on disk.
* **REQ-8.3: Full-Stack Project Synthesis & Terminal Test Supervision**:
  * Autonomous project generation, running test suites, capturing runtime tracebacks, and iteratively repairing code until all tests pass.

### Epic 9: Visual Perception & Deep Desktop Automation

* **REQ-9.1: Desktop Screen Vision**:
  * Screen capture, OCR, and visual UI element localization enabling Priya to "see" non-API desktop applications and click/type into them.
* **REQ-9.2: Cross-Application Orchestration**:
  * Controlling any installed Windows software (Excel, Photoshop, VS Code, Obsidian) through a combination of UI Automation (UIA) and native Windows APIs.

---

## 5. Non-Functional Requirements (NFRs)

* **Performance**: UI rendering at 60 FPS; backend API response times < 50ms for telemetry.
* **Extensibility**: Tool registry based on Python decorators for effortless creation of new tools.
* **Privacy & Local Safety**: No continuous microphone audio streaming to 3rd-party servers; VAD and wake-word verification done locally.
* **Safety Mandates**: Full adherence to `docs/06_SECURITY_SAFETY_AND_PERMISSIONS.md` (no unprompted git push, strict confirmation for financial/destructive actions).
* **Cross-Platform Readiness**: Core services structured cleanly so Linux/macOS compatibility can be enabled later if needed.

---

## 6. Universal Release Roadmap

```text
+-----------------------------------------------------------------------+
| Milestone 1 (M1): Autonomous Core & Tool Engine                       |
| - Python core daemon, LLM integration, basic file/system tools, CLI   |
+-----------------------------------------------------------------------+
                                   |
+----------------------------------v------------------------------------+
| Milestone 2 (M2): Real-time Audio, VAD & Proactive Heartbeat          |
| - Continuous follow-up, Edge-TTS streaming, proactive loop, media keys|
+-----------------------------------------------------------------------+
                                   |
+----------------------------------v------------------------------------+
| Milestone 3 (M3): Futuristic HTML/CSS/JS HUD & WebSockets             |
| - FastAPI WebSocket gateway, live visualizer, telemetry dashboard     |
+-----------------------------------------------------------------------+
                                   |
+----------------------------------v------------------------------------+
| Milestone 4 (M4): Relational Memory & Mobile Bridge                   |
| - PostgreSQL episodic memory, mood machine, Tailscale remote phone PWA|
+-----------------------------------------------------------------------+
                                   |
+----------------------------------v------------------------------------+
| Milestone 5 (M5): Universal Web Agency & Deep Ecosystem Integration   |
| - Headless browser automation (Playwright), email, calendar, booking  |
+-----------------------------------------------------------------------+
                                   |
+----------------------------------v------------------------------------+
| Milestone 6 (M6): Full Autonomous Engineer & Visual Desktop Companion|
| - Screen OCR/vision, test-driven self-healing coding, cross-app agency|
+-----------------------------------------------------------------------+
```
