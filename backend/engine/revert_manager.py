"""
Priya Revert & Rollback Manager.
Maintains atomic pre-edit snapshots in .priya_undo/ so that any autonomous code repair
or file modification can be instantly reverted on command.
"""

import os
import shutil
import time
from typing import Optional, List, Dict

UNDO_DIR_NAME = ".priya_undo"
_backup_history: List[Dict[str, str]] = []


def _get_undo_dir() -> str:
    """Returns absolute path to the local .priya_undo directory."""
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    undo_dir = os.path.join(project_root, UNDO_DIR_NAME)
    os.makedirs(undo_dir, exist_ok=True)
    return undo_dir


def create_file_backup(filepath: str) -> Optional[str]:
    """
    Creates an atomic timestamped backup copy of a file before Priya modifies it.
    Returns the backup file path or None if failed.
    """
    if not os.path.isfile(filepath):
        return None

    try:
        undo_dir = _get_undo_dir()
        base_name = os.path.basename(filepath)
        timestamp = int(time.time() * 1000)
        backup_filename = f"{timestamp}_{base_name}"
        backup_path = os.path.join(undo_dir, backup_filename)

        shutil.copy2(filepath, backup_path)
        _backup_history.append({
            "original_path": os.path.abspath(filepath),
            "backup_path": backup_path,
            "filename": base_name,
            "timestamp": timestamp
        })
        return backup_path
    except Exception as e:
        print(f"[RevertManager]: Failed to create backup for {filepath}: {e}")
        return None


def revert_last_file_change() -> str:
    """
    Restores the most recently modified file to its exact pre-edit backup snapshot.
    """
    global _backup_history
    if not _backup_history:
        return "There are no recent file changes to revert, Boss. Everything is already in its original state!"

    last_record = _backup_history.pop()
    original_path = last_record["original_path"]
    backup_path = last_record["backup_path"]
    filename = last_record["filename"]

    if not os.path.isfile(backup_path):
        return f"I couldn't find the backup snapshot for {filename}."

    try:
        shutil.copy2(backup_path, original_path)
        # Clean up the backup snapshot file after restoration
        try:
            os.remove(backup_path)
        except OSError:
            pass
        return f"Reverted {filename} back to its exact previous state before my edits, Boss!"
    except Exception as e:
        return f"Failed to restore {filename}: {e}"


def get_last_backup_info() -> Optional[Dict[str, str]]:
    """Returns metadata about the most recent backup."""
    if _backup_history:
        return _backup_history[-1]
    return None


def get_undo_history() -> List[Dict[str, str]]:
    """Returns the history of all backup snapshots created during this session."""
    return list(_backup_history)


