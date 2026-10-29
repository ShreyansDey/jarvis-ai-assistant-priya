"""Priya Desktop AI Assistant Backend Voice Launcher."""
import os
import sys
import time
import webbrowser

# Ensure backend directory is in sys.path for engine and library imports
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from server import run_server_in_thread
from engine.orchestrator import start_priya

if __name__ == "__main__":
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    print("=" * 60)
    print("  Priya AI — System Orchestrator & Cybernetic HUD")
    print("  Creator: Shreyans Dey | Project: Neumotron")
    print("=" * 60)

    # 1. Start Web Server in background thread
    print("\n[Priya HUD]: Launching FastAPI server on http://localhost:8000 ...")
    server = run_server_in_thread(port=8000)
    time.sleep(1.2)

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

