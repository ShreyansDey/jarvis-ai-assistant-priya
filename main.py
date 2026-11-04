"""Priya Desktop AI Assistant Root Launcher (Unified Terminal + Web HUD)."""
import os
import sys
import time
import webbrowser

# Add project root and backend to sys.path
project_root = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(project_root, "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Standard package imports (clean in IDE, no red squiggly lines!)
from backend.server import run_server_in_thread
from backend.engine.orchestrator import start_priya

# Bridge module identity so 'engine.*' and 'backend.engine.*' are identical in memory
import backend.server as _srv
import backend.engine.orchestrator as _orch
import backend.engine.audio as _aud
import backend.engine.persona_manager as _pm

sys.modules['server'] = _srv
sys.modules['engine.orchestrator'] = _orch
sys.modules['engine.audio'] = _aud
sys.modules['engine.persona_manager'] = _pm

if __name__ == "__main__":
    if sys.platform == "win32":
        try:  
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    print("=" * 60)
    print("  Priya AI — System Orchestrator & Cybernetic HUD")
    print("  Creator: Shreyans Dey | Project: Priya (AI_assistant)")
    print("=" * 60)

    # 1. Start Web Server in background thread
    print("\n[Priya HUD]: Launching FastAPI server on http://localhost:8000 ...")
    server = run_server_in_thread(port=8000)
    time.sleep(1.0)

    # 2. Open Web HUD in default browser
    try:
        webbrowser.open("http://localhost:8000")
    except Exception:
        pass

    # 3. Run voice assistant in foreground terminal
    try:
        start_priya()
    except KeyboardInterrupt:
        print("\n[Priya]: Shutting down gracefully. Goodbye!")
        sys.exit(0)
