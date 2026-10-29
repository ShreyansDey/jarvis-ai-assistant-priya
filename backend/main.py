"""Priya Desktop AI Assistant Backend Voice Launcher."""
import os
import sys

# Ensure backend directory is in sys.path for engine and library imports
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from engine.orchestrator import start_priya

if __name__ == "__main__":
    try:
        start_priya()
    except KeyboardInterrupt:
        print("\n[Priya]: Shutting down gracefully. Goodbye!")
        sys.exit(0)

