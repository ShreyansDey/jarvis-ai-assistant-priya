"""
B.Sc. CS Multi-Language Toolchain (F3)
Compiles and executes C, C++, Java, and Python files safely with timeout protection,
clean spoken output summaries, and automatic temporary binary cleanup.
"""

import os
import re
import sys
import uuid
import tempfile
import subprocess
from typing import Optional


def _resolve_source_file(target: str) -> Optional[str]:
    """Resolves a filename or path across user folders and all mounted local drives on any device."""
    clean = (target or "").strip().strip('"').strip("'")
    if not clean:
        return None
    if os.path.isfile(clean):
        return os.path.abspath(clean)

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    home = os.path.expanduser("~")

    # Tier 1: Fast scan of project & common user directories (including OneDrive)
    fast_roots = [
        project_root,
        os.path.join(home, "Desktop"),
        os.path.join(home, "Documents"),
        os.path.join(home, "Downloads"),
        os.path.join(home, "OneDrive", "Desktop"),
        os.path.join(home, "OneDrive", "Documents"),
        home,
    ]

    # Tier 2: Universal scan across all mounted local fixed drives on any machine
    drive_roots = []
    try:
        import psutil
        for part in psutil.disk_partitions(all=False):
            if "cdrom" in (part.opts or "").lower():
                continue
            if part.mountpoint and os.path.isdir(part.mountpoint):
                drive_roots.append(part.mountpoint)
    except Exception:
        pass

    target_lower = clean.lower()
    skip_dirs = {
        ".git", ".venv", "venv", "node_modules", "__pycache__",
        "windows", "program files", "program files (x86)", "programdata",
        "appdata", "$recycle.bin", "system volume information", "recovery"
    }

    visited = set()
    for root_dir in fast_roots + drive_roots:
        if not os.path.isdir(root_dir):
            continue
        norm_root = os.path.normcase(os.path.abspath(root_dir))
        if norm_root in visited:
            continue
        visited.add(norm_root)

        for root, dirs, files in os.walk(root_dir, onerror=lambda _: None):
            dirs[:] = [d for d in dirs if d.lower() not in skip_dirs and not d.startswith(".")]
            for f in files:
                if f.lower() == target_lower:
                    return os.path.join(root, f)
    return None


def _summarize_output(text: str, limit: int = 240) -> str:
    cleaned = " ".join((text or "").strip().splitlines())
    if len(cleaned) > limit:
        return cleaned[:limit] + "..."
    return cleaned


def compile_and_run_file(query_or_path: str) -> str:
    """Finds, compiles (if needed), and runs a .c, .cpp, .java, or .py file."""
    match = re.search(r"([A-Za-z0-9_./\\-]+\.(?:cpp|cc|c|java|py))", query_or_path or "", re.IGNORECASE)
    raw_target = match.group(1) if match else (query_or_path or "").strip()

    filepath = _resolve_source_file(raw_target)
    if not filepath:
        return f"I couldn't find '{raw_target}' in your project or Documents/Desktop, Boss."

    filename = os.path.basename(filepath)
    ext = os.path.splitext(filename)[1].lower()
    temp_exe = None

    try:
        if ext in (".c", ".cpp", ".cc"):
            compiler = "gcc" if ext == ".c" else "g++"
            temp_exe = os.path.join(tempfile.gettempdir(), f"priya_run_{uuid.uuid4().hex[:8]}.exe")
            comp = subprocess.run([compiler, filepath, "-o", temp_exe], capture_output=True, text=True, timeout=15)
            if comp.returncode != 0:
                err = _summarize_output(comp.stderr or comp.stdout)
                return f"Compilation failed for {filename} using {compiler}. Error: {err}"
            run_cmd = [temp_exe]

        elif ext == ".java":
            comp = subprocess.run(["javac", filepath], capture_output=True, text=True, timeout=15)
            if comp.returncode != 0:
                err = _summarize_output(comp.stderr or comp.stdout)
                return f"Java compilation failed for {filename}. Error: {err}"
            class_name = os.path.splitext(filename)[0]
            run_cmd = ["java", "-cp", os.path.dirname(filepath), class_name]

        elif ext == ".py":
            run_cmd = [sys.executable, filepath]

        else:
            return f"Unsupported file type '{ext}'. I support .c, .cpp, .java, and .py files, Boss."

        res = subprocess.run(run_cmd, capture_output=True, text=True, timeout=10, cwd=os.path.dirname(filepath))
        out = _summarize_output(res.stdout)
        err = _summarize_output(res.stderr)

        if res.returncode != 0:
            return f"{filename} exited with code {res.returncode}. Error: {err or out or 'Unknown runtime error'}"
        if out:
            return f"Executed {filename} successfully, Boss. Output: {out}"
        return f"Executed {filename} successfully with no console output, Boss."

    except FileNotFoundError as e:
        return f"Compiler or runtime not found in PATH ({e.filename}), Boss."
    except subprocess.TimeoutExpired:
        return f"{filename} timed out after 10 seconds (possible infinite loop), Boss."
    except Exception as e:
        return f"Error running {filename}: {e}"
    finally:
        if temp_exe and os.path.exists(temp_exe):
            try:
                os.remove(temp_exe)
            except OSError:
                pass
