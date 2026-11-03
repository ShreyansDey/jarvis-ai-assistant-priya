# Priya AI Assistant — Complete Setup & Quickstart Guide

Welcome to **Priya**, an autonomous AI desktop companion, proactive companion, and cybernetic system orchestrator designed for Windows 11.

This guide provides end-to-end instructions for configuring, initializing, and launching Priya on any compatible Windows PC.

---

## ⚡ Quickstart (TL;DR for Developers)

```powershell
# 1. Clone the repository
git clone https://github.com/shreyans-dey/AI_assistant.git
cd AI_assistant

# 2. Create and activate a Python virtual environment (Python 3.11+)
python -m venv .venv
.venv\Scripts\activate

# 3. Install required dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. Create your local .env configuration from the template
copy .env.example .env

# 5. Initialize the PostgreSQL database
# (Ensure PostgreSQL service is running and priya_db exists)
python backend/migrations/run_migrations.py

# 6. Launch Priya (Starts Web HUD + Voice Engine + Browser)
python main.py
```

---

## 📋 System Prerequisites

Before running Priya, ensure your system meets the following requirements:

| Component | Requirement | Notes |
| :--- | :--- | :--- |
| **Operating System** | Windows 10 / 11 (64-bit) | Required for Windows accessibility nodes, UIAutomation, and Edge-TTS |
| **Python** | Python 3.11 or 3.12 | Recommended: Installed via [python.org](https://www.python.org/) with *"Add Python to PATH"* checked |
| **Database** | PostgreSQL 15+ | Required for episodic memory, conversation history, and emotional state tracking |
| **Audio Hardware** | Microphone & Speakers / Headset | Required for speech recognition and neural vocal feedback |
| **Internet Access** | Active Broadband Connection | Required for Gemini/Groq LLM reasoning and Edge-TTS voice generation |

---

## 🛠️ Step-by-Step Installation & Configuration

### Step 1: Virtual Environment Setup

Always run Priya inside an isolated virtual environment to prevent package version conflicts.

In **PowerShell** or **Command Prompt**:
```powershell
# Navigate into the project folder
cd "D:\path\to\AI_assistant"

# Create .venv
python -m venv .venv

# Activate the virtual environment
.venv\Scripts\activate
```

> [!NOTE]
> If PowerShell throws `PSSecurityException` or states that script execution is disabled on your system, enable script execution for your user by running:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

---

### Step 2: Install Dependencies

With `.venv` active, install the pinned project requirements:
```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

#### What's Installed:
* **Audio & Speech**: `edge-tts` (Microsoft Azure Neural TTS), `pygame` (audio playback), `SpeechRecognition` (voice input).
* **Database & Environment**: `psycopg2-binary` (PostgreSQL client), `python-dotenv` (safe environment loading).
* **Web Gateway**: `fastapi`, `uvicorn[standard]`, `websockets` (real-time glassmorphic Web HUD).
* **System Supervision**: `psutil`, `requests`, `Pillow`.

---

### Step 3: Obtain API Keys

Priya uses a resilient multi-provider LLM brain with automatic failover. At minimum, you will need a **Gemini API Key**:

1. **Google Gemini API Key (Primary Brain - Free Tier)**:
   * Visit [Google AI Studio](https://aistudio.google.com/).
   * Click **Get API key** and generate a new key.
   * Priya uses `gemini-2.5-flash` for ultra-fast, structured reasoning.

2. **Groq Cloud API Key (Automatic High-Availability Failover - Free Tier)**:
   * Visit [Groq Cloud Console](https://console.groq.com/).
   * Sign in and generate an API key in **API Keys**.
   * Priya automatically fails over to Groq (`openai/gpt-oss-120b` or `qwen/qwen3.8-27b`) if network latency occurs.

---

### Step 4: Configure Environment Variables (`.env`)

Copy the template file `.env.example` to `.env`:

```powershell
copy .env.example .env
```

Open `.env` in your text editor (VS Code, Notepad, etc.) and fill in your details:

```ini
# ==============================================================================
# Priya AI Assistant — Environment Variables Configuration
# ==============================================================================

# 1. AI Reasoning Brains
GEMINI_API_KEY=AIzaSy...your_actual_gemini_key_here
GROQ_API_KEY=gsk_...your_actual_groq_key_here

# 2. PostgreSQL Memory Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=priya_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_postgres_password

# 3. Server & Network Security
SERVER_HOST=127.0.0.1
SERVER_PORT=8000
API_TOKEN=

# 4. User Profile & Personalization
USER_NAME=YourName
USER_NICKNAME=Boss
WORKSPACE_DIR=C:\Users\YourUser\Projects
```

> [!IMPORTANT]
> The `.env` file contains your private API credentials and local paths. It is automatically ignored by `.gitignore` and **must never be committed to Git**.

---

### Step 5: PostgreSQL Database Setup & Migrations

Priya stores long-term conversational memory, factual extraction, and emotional states in PostgreSQL.

#### 1. Create the Database:
Using `psql` (PostgreSQL CLI) or **pgAdmin**:
```sql
CREATE DATABASE priya_db;
```
Or via Windows Command Prompt:
```cmd
createdb -U postgres priya_db
```

#### 2. Run Automatic Migrations:
Execute the migration script to construct the relational schemas (`schema_migrations`, `conversations`, `memories`, `mood_logs`):
```powershell
python backend/migrations/run_migrations.py
```

Expected output:
```text
[PostgreSQL]: Checking database migrations...
[Applying]: 001_initial_schema.sql...
[Success]: Applied 001_initial_schema.sql
[Applying]: 002_mood_tracker.sql...
[Success]: Applied 002_mood_tracker.sql
[Status]: Successfully applied 2 new migration(s)!
```

---

### Step 6: Launching Priya

Start the unified system launcher:

```powershell
python main.py
```

### What Happens on Startup:
1. **FastAPI Web Server** starts on `http://127.0.0.1:8000`.
2. **Default Browser** automatically opens the Cybernetic Glassmorphic Web HUD.
3. **Voice Engine & Orchestrator** initiates the microphone listening loop in your terminal with Azure Neural Voice ready.
4. **Proactive Companion & AST Sentinel** begins monitoring active coding workspaces in the background.

---

## 🎯 Alternative Execution Modes

If you want to run specific components independently:

| Component | Command | Description |
| :--- | :--- | :--- |
| **Unified System (Recommended)** | `python main.py` | Full system: Web HUD + Background Server + Voice Loop + Browser |
| **Web HUD Server Only** | `python backend/server.py` | Starts FastAPI & WebSockets without starting the voice audio loop |
| **Voice Engine Only** | `python backend/engine/orchestrator.py` | Runs the terminal voice assistant without the web interface |
| **Database Migrations** | `python backend/migrations/run_migrations.py` | Validates and applies pending PostgreSQL schemas |

---

## 🎙️ Core Interaction & Voice Commands

Once Priya is running, speak into your microphone or type commands in the Web HUD:

* **Wake Words & Greetings**:
  * *"Hey Priya"* / *"Priya, are you there?"*
* **Developer & System Operations**:
  * *"Priya, check system health"* — Reports CPU, RAM, and battery metrics.
  * *"Priya, fix it"* — Diagnoses syntax errors on active screen/clipboard, creates an atomic undo backup, and applies a verified AST fix.
  * *"Priya, undo"* / *"revert"* — Instantly rolls back the last autonomous code edit.
* **Proactive & Confidential Tools**:
  * *"Priya, check unread messages"* — Ghost Mode reads WhatsApp/Instagram without triggering read receipts.
  * *"Priya, run footprint audit"* — OSINT scan across GitHub, LeetCode, CodeChef, Dev.to, and Reddit.
* **Media & Utility**:
  * *"Priya, play lofi on YouTube"*
  * *"Priya, what is on my clipboard?"*

---

## ❓ Troubleshooting & FAQs

### 1. `psycopg2.OperationalError: could not connect to server`
* **Cause**: PostgreSQL service is stopped or port `5432` is blocked.
* **Fix**: Open Windows Services (`services.msc`), find **postgresql-x64-XX**, and click **Start**. Ensure credentials in `.env` match your PostgreSQL password.

### 2. `NameError: name 'os' is not defined`
* **Cause**: Running an outdated file version.
* **Fix**: Run `git pull origin main` to ensure you have the latest stabilized imports across `apis.py`, `commands.py`, and `osint.py`.

### 3. Microphone is not detecting audio
* **Cause**: Default Windows recording device is muted or not selected.
* **Fix**: Check Windows Sound Settings (`mmsys.cpl`) -> **Recording** tab. Ensure your active microphone is set as the **Default Device**.

### 4. Port 8000 is already in use
* **Cause**: Another service or previous Priya instance is using port 8000.
* **Fix**: Edit `SERVER_PORT=8080` in your `.env` file, or terminate the existing process via PowerShell:
  ```powershell
  Stop-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess -Force
  ```

---

## 🔒 Security & Privacy Notice

* **Zero Cloud Secret Leaks**: All API keys and secrets stay exclusively in your local `.env`.
* **Confidential Ghost Mode**: Message previews are evaluated locally in-memory and are never stored or uploaded.
* **Atomic Rollback**: All autonomous file modifications create instantaneous shadow backups in `.priya_undo/`.

