"""Priya AI Assistant Backend Package."""
import os
import sys

# Configure UTF-8 encoding on Windows console to prevent charmap UnicodeEncodeErrors
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Ensure backend root is in sys.path for direct module resolution
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

try:
    import engine
    import libraries
    import server

    sys.modules['backend.engine'] = engine
    sys.modules['backend.libraries'] = libraries
    sys.modules['backend.server'] = server
except Exception:
    pass
