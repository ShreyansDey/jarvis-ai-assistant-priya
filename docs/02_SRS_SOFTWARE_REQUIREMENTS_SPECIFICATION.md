# 02. Software Requirements Specification (SRS)

Conforming to IEEE Std 830-1998 Format

**Project Name:** Neumotron AI System  
**Version:** 1.0.0  
**Date:** October 2026  

---

## 1. Introduction

### 1.1 Purpose

This document specifies the software requirements for **Neumotron**, an autonomous, proactive, voice-interactive desktop assistant with deep operating system agency and remote mobile connectivity.

### 1.2 Document Conventions

* **`MUST` / `SHALL`**: Mandatory requirement without exception.
* **`SHOULD`**: High-priority recommendation.
* **`MAY`**: Optional or future-phase capability.

### 1.3 Intended Audience

This specification is intended for software engineers, systems architects, and UI/UX developers constructing the Neumotron platform.

### 1.4 Project Scope

Neumotron encompasses:

* A local Python 3.11+ asynchronous engine orchestrating AI cognition, audio pipelines, and OS automation.
* A high-performance WebSocket and REST API powered by FastAPI.
* An HTML5, CSS3, and Vanilla JavaScript HUD interface providing real-time audio visualization, system telemetry, and manual control.
* A dual-tier persistent storage architecture (SQLite WAL + Vector Store).
* A secure remote bridge for mobile control.

---

## 2. Overall Description

### 2.1 Product Perspective

Neumotron operates as a resident background service (daemon) on the host Windows operating system. It interfaces directly with Windows system APIs, local audio hardware (input/output), the local filesystem, and external AI inference endpoints (e.g., Google Gemini API or local Ollama instances).

```text
+-------------------------------------------------------------------------+
|                              HOST OS (WINDOWS)                          |
|                                                                         |
|  [Audio Input/Output]    [Filesystem / Shell]      [Hardware / Telemetry]|
|           ^                       ^                          ^          |
|           |                       |                          |          |
|  +--------v-----------------------v--------------------------v-------+  |
|  |                 NEUMOTRON CORE BACKEND (Python/FastAPI)            |  |
|  |  * VAD / STT Audio Engine       * Tool Sandbox Execution Engine   |  |
|  |  * LLM Function-Calling Brain   * Proactive Heartbeat Daemon      |  |
|  |  * Neural TTS Streamer          * SQLite / Vector Memory Store    |  |
|  +------------------------------------^------------------------------+  |
|                                       | WebSockets (JSON + Binary Audio)|
|  +------------------------------------v------------------------------+  |
|  |                 NEUMOTRON HUD (HTML5 / CSS3 / Vanilla JS Frontend)|  |
|  |  * Web Audio Visualizer (HUD)   * Real-Time Telemetry Gauges      |  |
|  |  * Live Dialogue Transcript     * Action Approval Modal           |  |
|  +-------------------------------------------------------------------+  |
+-------------------------------------------------------------------------+
```

### 2.2 Operating Environment

* **Host Operating System**: Microsoft Windows 10/11 (64-bit).
* **Python Runtime**: Python 3.11.x or 3.12.x.
* **Frontend Runtime**: Modern web browser (Chrome, Edge, Firefox) or Python `pywebview` window (No Node.js/npm required).
* **Hardware Requirements**:
  * Minimum 4-core x86_64 CPU.
  * Minimum 8GB RAM (16GB recommended for local Whisper/Ollama execution).
  * DirectSound or WASAPI compatible microphone and audio output.
  * Network connection for external LLM API querying.

---

## 3. External Interface Requirements

### 3.1 User Interfaces (UI)

* **GUI-01 (Head-Up Display)**: The frontend MUST render a responsive dashboard displaying:
  * Central interactive animated sphere / dynamic soundwave (idle, listening, thinking, speaking).
  * System telemetry (CPU %, RAM %, Battery %, Active Process Count).
  * Rolling dialogue stream with message categorization (User, Neumotron, System Action, Proactive Alert).
* **GUI-02 (Action Confirmation Dialog)**: Destructive actions (e.g., file deletion, process termination) MUST render a modal prompt requiring explicit user approval unless white-listed.

### 3.2 Hardware Interfaces

* **HW-01 (Microphone Stream)**: Backend MUST capture continuous 16kHz, 16-bit mono PCM audio from the primary audio input device.
* **HW-02 (Speaker Output)**: Backend and/or frontend MUST output 24kHz / 48kHz audio streams with support for immediate pause/clear buffer operations.

### 3.3 Software Interfaces

* **SW-01 (Windows Native Shell)**: System MUST interface via `subprocess` and `pywin32` with PowerShell and Windows Shell APIs for window management, registry reading, and process inspection.
* **SW-02 (LLM API Endpoint)**: System MUST support standard REST / gRPC client connections to Google Gemini 1.5/2.0 APIs or local OpenAI-compatible endpoints (Ollama/vLLM).
* **SW-03 (Database Engine)**: Local storage MUST utilize SQLite in Write-Ahead Logging (`PRAGMA journal_mode=WAL;`) for high-concurrency read/write operations.

### 3.4 Communications Interfaces

* **COM-01 (WebSocket Protocol)**: System SHALL expose a WebSocket endpoint at `ws://127.0.0.1:8000/ws/stream` for bidirectional frame delivery (JSON messages and raw binary audio chunks).
* **COM-02 (REST API)**: System SHALL expose standard OpenAPI-documented endpoints for telemetry, memory querying, and tool execution.

---

## 4. Specific Functional Requirements

### 4.1 Voice Activity Detection & Audio Ingestion

* **REQ-AUDIO-01**: The system SHALL run Silero VAD over 30ms audio windows.
* **REQ-AUDIO-02**: Speech probabilities exceeding 0.65 for more than 200ms SHALL trigger a state transition from `IDLE` to `LISTENING`.
* **REQ-AUDIO-03**: Silence exceeding 800ms after active speech SHALL trigger `END_OF_SPEECH` and initiate transcription.

### 4.2 Speech Recognition (STT)

* **REQ-STT-01**: Upon `END_OF_SPEECH`, the accumulated audio buffer SHALL be dispatched to the transcription engine.
* **REQ-STT-02**: The transcription engine SHALL emit recognized text within 350ms of audio buffer dispatch.
* **REQ-STT-03**: If transcription output is empty or below acoustic confidence threshold, the system SHALL silently revert to `IDLE`.

### 4.3 Cognition & Tool Calling

* **REQ-COG-01**: Transcription text SHALL be injected into the conversation context with current system prompt, active timestamp, and retrieved episodic memories.
* **REQ-COG-02**: When the LLM outputs a structured tool call (e.g., `open_application`, `search_files`, `get_system_health`), the dispatcher SHALL execute the tool and return the output to the LLM before finalizing the verbal response.
* **REQ-COG-03**: The system SHALL maintain a maximum response generation latency under 600ms for first token emission.

### 4.4 Speech Synthesis (TTS)

* **REQ-TTS-01**: As the LLM streams text tokens, the system SHALL chunk tokens by sentence boundary delimiters (`.`, `!`, `?`, `\n`).
* **REQ-TTS-02**: Audio buffers SHALL be streamed to the client immediately upon generation, avoiding waiting for the complete LLM response.
* **REQ-TTS-03**: If `USER_INTERRUPT` event is triggered during synthesis, ongoing TTS synthesis tasks SHALL be immediately cancelled and audio playback buffers flushed within 100ms.

### 4.5 Proactive Cognition Engine

* **REQ-PRO-01**: An asynchronous daemon SHALL execute every 45 seconds (configurable).
* **REQ-PRO-02**: The daemon SHALL evaluate the **Initiative Matrix**:
  $$\text{Initiative Score} = w_1 \cdot T_{\text{elapsed}} + w_2 \cdot S_{\text{trigger}} + w_3 \cdot U_{\text{affinity}} - \text{Interruption Cost}$$
* **REQ-PRO-03**: If the Initiative Score exceeds the threshold $\Theta = 0.75$, the proactive engine SHALL formulate a contextual message and dispatch it to the TTS and HUD pipeline.
* **REQ-PRO-04**: The system SHALL enforce a minimum cooldown period of 20 minutes between non-critical proactive verbal interruptions.

### 4.6 Operating System Action Matrix

* **REQ-ACT-01 (File System)**: System SHALL provide tools to:
  * Read file contents with configurable line bounds.
  * Search filenames matching regex/glob across defined user directories (`Desktop`, `Documents`, `Downloads`, `Projects`).
  * Create, copy, or move files with automatic destination directory creation.
* **REQ-ACT-02 (Process Management)**: System SHALL provide tools to:
  * List top $N$ processes sorted by CPU or Memory consumption.
  * Safely terminate a specified PID upon user approval.
* **REQ-ACT-03 (System Commands)**: System SHALL execute arbitrary PowerShell commands within a configurable timeout (default: 15 seconds).

---

## 5. System State Machine

```text
      +-------------------------------------------------------+
      |                                                       |
      v                                                       |
  +-------+      VAD Speech Detected       +-----------+      |
  | IDLE  | -----------------------------> | LISTENING |      |
  +---+---+                                +-----+-----+      |
      |                                          |            |
      | Heartbeat                                | Silence    | User
      | Trigger                                  | Detected   | Interrupt
      v                                          v            |
+-----------+    Formulate Remark          +-----------+      |
| PROACTIVE | ---------------------------> | THINKING  |      |
+-----------+                              +-----+-----+      |
                                                 |            |
                                                 | First Chunk|
                                                 v            |
                                           +-----------+      |
                                           | SPEAKING  |------+
                                           +-----+-----+
                                                 |
                                                 | Playback Complete
                                                 +------------> (IDLE)
```

---

## 6. Non-Functional Specifications

### 6.1 Reliability & Resilience

* System SHALL recover gracefully from network disconnection (fallback to local notification or retry loop).
* Long-running background daemon SHALL implement unhandled exception handlers preventing crash of the primary server process.

### 6.2 Security & Data Protection

* WebSocket and HTTP APIs MUST bind to `127.0.0.1` by default to prevent unauthorized local network access.
* API tokens MUST be required for any remote or mobile connection.
* The system SHALL maintain an append-only action audit log recording timestamp, tool name, arguments, and execution result.
