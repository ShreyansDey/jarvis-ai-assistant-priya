"""
Automated Git Command Officer (F5)
Provides voice/HUD Git status, recent commit logs, safe branch creation,
and D2 Stark-Override-gated commit/push operations.
"""

import os
import re
import time
import subprocess


def _repo_root() -> str:
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _run_git(args: list, timeout: int = 10) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git"] + args,
        cwd=_repo_root(),
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def get_git_status() -> str:
    """Returns active branch and counts of modified/untracked files."""
    try:
        res = _run_git(["status", "-sb"])
        if res.returncode != 0:
            return "This folder is not a Git repository or git failed, Boss."
        lines = [l for l in res.stdout.splitlines() if l.strip()]
        branch_line = lines[0].replace("## ", "").strip() if lines else "unknown"
        changes = lines[1:]
        if not changes:
            return f"On branch {branch_line}. Working tree is completely clean, Boss."
        return f"On branch {branch_line}. You have {len(changes)} modified or untracked files, Boss."
    except Exception as e:
        return f"Git status error: {e}"


def get_git_log(limit: int = 3) -> str:
    """Returns the most recent commit messages."""
    try:
        res = _run_git(["log", f"-n{limit}", "--oneline"])
        if res.returncode != 0 or not res.stdout.strip():
            return "Couldn't retrieve recent commits, Boss."
        commits = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        return f"Last {len(commits)} commits: " + "; ".join(commits) + "."
    except Exception as e:
        return f"Git log error: {e}"


def create_git_branch(branch_name: str) -> str:
    """Creates and switches to a sanitized Git branch."""
    clean = re.sub(r"[^a-zA-Z0-9_/-]+", "-", (branch_name or "").strip()).strip("-")
    if not clean:
        return "Please specify a valid branch name, Boss."
    try:
        res = _run_git(["checkout", "-b", clean])
        if res.returncode == 0:
            return f"Created and switched to branch '{clean}', Boss."
        return f"Couldn't create branch '{clean}': {res.stderr.strip()}"
    except Exception as e:
        return f"Git branch error: {e}"


def handle_git_command(query: str, override: bool = False) -> str:
    """Master router for Git Officer voice/HUD commands."""
    q = (query or "").lower()

    if any(k in q for k in ["log", "recent commit", "history", "last commit"]):
        return get_git_log(3)

    if any(k in q for k in ["create branch", "new branch", "checkout -b"]):
        m = re.search(r"(?:create|new)\s+(?:git\s+)?branch\s+([a-zA-Z0-9_/-]+)", query or "", re.IGNORECASE)
        branch = m.group(1) if m else ""
        return create_git_branch(branch)

    if any(k in q for k in ["commit", "push"]):
        if not override:
            try:
                import libraries.protocols as proto
                proto._pending_protocol = {
                    "name": "Git Commit & Push",
                    "fn": lambda: handle_git_command(query, override=True),
                    "expires_at": time.time() + 30,
                }
            except Exception:
                pass
            return (
                f"{get_git_status()} Say 'Override protocol' or 'I authorize it' within 30 seconds "
                "if you want me to stage, commit, and push these changes."
            )
        try:
            _run_git(["add", "-A"])
            c_res = _run_git(["commit", "-m", "chore: automated commit via Priya Git Officer"])
            if c_res.returncode != 0 and "nothing to commit" not in (c_res.stdout + c_res.stderr).lower():
                return f"Git commit notice: {(c_res.stderr or c_res.stdout).strip()}"
            p_res = _run_git(["push"], timeout=20)
            if p_res.returncode == 0:
                return "All changes committed and pushed to origin, Boss."
            return f"Committed locally, but push returned: {p_res.stderr.strip()}"
        except Exception as e:
            return f"Git commit/push error: {e}"

    return get_git_status()


def execute_code_red(override: bool = False) -> str:
    """D6: Protocol Code Red — Creates a timestamped recovery branch and pushes dirty files on D2 Override."""
    from datetime import datetime

    status_res = _run_git(["status", "--porcelain"])
    dirty_lines = [l for l in status_res.stdout.splitlines() if l.strip()]
    if not dirty_lines:
        return "Working tree is already clean, Boss. No Code Red backup needed."

    if not override:
        try:
            import libraries.protocols as proto
            proto._pending_protocol = {
                "name": "Protocol Code Red",
                "fn": lambda: execute_code_red(override=True),
                "expires_at": time.time() + 30,
            }
        except Exception:
            pass
        return (
            f"Boss, Protocol Code Red will snapshot {len(dirty_lines)} dirty files onto a new emergency "
            "recovery branch and push to GitHub. Say 'Override protocol' or 'I authorize it' to proceed."
        )

    branch = f"emergency/code-red-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    try:
        b_res = _run_git(["checkout", "-b", branch])
        if b_res.returncode != 0:
            return f"Code Red branch creation failed: {b_res.stderr.strip()}"
        _run_git(["add", "-A"])
        c_res = _run_git(["commit", "-m", f"chore(emergency): Code Red snapshot ({branch})"])
        if c_res.returncode != 0:
            return f"Code Red commit failed: {(c_res.stderr or c_res.stdout).strip()}"
        p_res = _run_git(["push", "-u", "origin", branch], timeout=25)
        if p_res.returncode == 0:
            return f"Protocol Code Red complete, Boss. Emergency backup pushed to branch '{branch}'."
        return f"Committed to '{branch}', but push failed: {p_res.stderr.strip()}"
    except Exception as e:
        return f"Code Red execution error: {e}"
