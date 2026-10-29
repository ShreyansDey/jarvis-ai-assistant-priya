# Priya — Autonomous AI Desktop Companion & System Orchestrator

[![Status](https://img.shields.io/badge/Status-Active%20Development-blue.svg)](#)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Visibility](https://img.shields.io/badge/Visibility-Private-red.svg)](#)

> **Priya** (Project Neumotron) is an advanced, emotionally intelligent, proactive AI desktop assistant and system orchestrator. Unlike conventional passive voice assistants, Priya is context-aware, possesses situational agency, speaks with natural human intonation, and executes complex system actions across your operating system.

---

## 🌟 Core Pillars & Capabilities

### 1. 🎙️ Natural Human Vocal Intelligence
* Powered by **Microsoft Azure Neural Voice Engine** (`en-IN-NeerjaNeural`).
* Lifelike cadence, natural breathing, micro-pauses, and authentic conversational warmth with zero robotic artifacting.
* Dual-mode audio pipeline with automatic Bluetooth headset and PC microphone arbitration.

### 2. 🧠 Universal Multilingual Brain (Gemini Flash-Lite)
* Autonomous intent router capable of parsing natural, colloquial speech across **English, Hindi, and Bengali**.
* Seamless tool dispatching: turns freeform natural speech into deterministic, type-safe Python function calls.
* Conversational fallback with tailored personality, wit, and emotional resonance.

### 3. 💻 Deep Operating System Agency
* **Filesystem Automation**: Automatic categorization and organization of messy directories (Downloads, Documents), deep filesystem search across drives.
* **Process Supervision & Telemetry**: Real-time CPU, RAM, and battery analytics; detects and terminates resource hogs.
* **Desktop & Window Management**: Instant workspace minimization ("Boss Key"), active foreground window awareness.
* **Hardware Controls**: Granular system volume management, desktop screen capture, and instant workstation locking.

### 4. 🏗️ Autonomous Project Architect
* Generates, scaffolds, writes, and tests complete multi-file software projects on voice command.
* Multi-language support: Python, C, C++, Java, JavaScript, and Modern Web.
* Direct integration with development environments and interactive program execution loops.

### 5. 🗄️ Persistent Episodic Memory & Emotions *(In Development)*
* Multi-tier SQLite memory architecture tracking user habits, preferences, and project history.
* Sentiment and mood tracking to dynamically adjust tone and empathy based on user workload.

---

## 📁 Architecture Overview

```text
Neumotron/
│
├── docs/                      # Architectural specifications & SRS documents
├── engine/                    # Core Python Assistant Engines
│   ├── apis.py                # LLM integration, intent routing, external APIs
│   ├── audio.py               # Neural TTS voice & speech recognition
│   ├── commands.py            # Central decision engine & command dispatcher
│   ├── orchestrator.py        # Listening loop & wake-word detection
│   ├── project_architect.py   # Autonomous code generation & scaffolding
│   └── system.py              # Native Windows OS automation tools
│
├── libraries/                 # Media, sites, and wake-word definitions
├── models/                    # Local neural voice & acoustic models
├── main.py                    # Application lifecycle entry point
└── requirements.txt           # Python dependencies
```

---

## 👤 Author
* **Shreyans Dey** — *Architect & Lead Developer*

