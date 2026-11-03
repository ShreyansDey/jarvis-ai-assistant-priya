# 10 — GitHub Automation & Git Push Protocol

> **Classification**: Project Priya Standard Operating Procedure (SOP)  
> **Mandatory Rule**: **1 Change = 1 Commit = 1 Push**  
> **Target Audience**: AI Agents & Engineering Contributors  
> **Last Updated**: November 2026

---

## 1. The Core Philosophy & Golden Rule

In Project Priya (`AI_assistant`), all code modifications must follow the **Strict Atomic Git Protocol**:

$$\text{Total Changes} = \text{Total Commits} = \text{Total Pushes}$$

### Why This Rule Exists:
1. **Granular Traceability**: Every bug fix, feature addition, and refactoring step has its own isolated commit hash, making git diffs and bisecting effortless.
2. **Instant Synchronization**: Remote GitHub stays 100% in sync after every logical step rather than accumulating massive, fragile "kitchen sink" commits.
3. **Safe Rollbacks**: If any specific feature ever causes a regression, that exact commit can be reverted cleanly without undoing other unrelated work.

---

## 2. The Cardinal Permission Boundary

> [!CAUTION]
> **MANDATORY RULE FOR AI AGENTS:**
> **Never commit or push code autonomously without explicit, direct user instructions.**
> 
> Even if a script or task is complete, the agent must stage/modify files locally, verify that everything compiles with 0 errors, and ask the user for confirmation before executing commits and pushes.

---

## 3. The Automated Multi-Commit Push Pattern (Python Script)

When multiple files are modified across different modules, do **not** run a blind `git commit -a`. Instead, execute an automated Python automation script that handles each logical unit sequentially:

```python
import subprocess
import sys

# Define atomic changes: each item is 1 Commit and 1 Push
commits = [
    {
        "files": ["backend/engine/audio.py"],
        "msg": "fix(audio): optimize vocal DSP and frequency modulation"
    },
    {
        "files": ["backend/server.py"],
        "msg": "fix(security): harden server host binding and timing comparisons"
    },
    {
        "files": ["docs/09_SECURITY_AUDIT_AND_PENETRATION_TESTING_GUIDE.md"],
        "msg": "docs: add comprehensive security audit and penetration testing playbook"
    }
]

def run(cmd):
    print(f"Executing: {cmd}", flush=True)
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if res.stdout:
        print(res.stdout.strip(), flush=True)
    if res.returncode != 0:
        print(f"STDERR: {res.stderr.strip()}", flush=True)
        sys.exit(res.returncode)

for idx, c in enumerate(commits, 1):
    print(f"\n--- [Step {idx}/{len(commits)}] Commit & Push: {c['msg']} ---", flush=True)
    for f in c["files"]:
        run(f'git add "{f}"')
    
    # Check if anything was actually staged
    status_check = subprocess.run('git diff --cached --quiet', shell=True)
    if status_check.returncode != 0:
        run(f'git commit -m "{c["msg"]}"')
        run("git push origin main")
    else:
        print("Nothing staged for this commit (already up to date).", flush=True)

print("\n=== ALL COMMITS AND PUSHES COMPLETED SUCCESSFULLY! ===", flush=True)
```

---

## 4. Sandbox & Network Execution Requirements

### Antigravity Sandbox Execution Rule:
- **Standard Git Commands (`git status`, `git diff`, `git add`)**: Run inside the standard terminal sandbox (`BypassSandbox: false`).
- **`git push` / Remote Network Calls**: The standard sandbox isolates network traffic. Therefore, any command that pushes to `github.com` must be executed with:
  ```json
  "BypassSandbox": true
  ```
  *(Requires user confirmation to ensure no unauthorized network traffic leaves the machine).*

---

## 5. Commit Message Standard (Conventional Commits)

All commit messages in Project Priya follow the **Conventional Commits v1.0.0** specification:

| Prefix | Usage Example |
| :--- | :--- |
| `feat(...)` | A new feature or capability (`feat(comms): add ghost mode message reader`) |
| `fix(...)` | A bug fix or security patch (`fix(security): resolve timing attack on auth token`) |
| `refactor(...)` | Code restructuring without changing behavior (`refactor(privacy): decouple pii`) |
| `docs(...)` | Documentation additions or updates (`docs: update jarvis capabilities roadmap`) |
| `chore(...)` | Maintenance, `.gitignore`, dependencies (`chore(deps): update requirements`) |
| `style(...)` | Formatting, CSS classes, whitespace cleanup (`style(ui): fix scrollbars`) |

---

## 6. Pre-Push Verification Checklist

Before running any push script, the engineer or AI agent MUST verify:
- [ ] **No Secrets Staged**: Verify `.env` is NOT in `git status`.
- [ ] **Compilation Passed**: Run `python -m py_compile <modified_files>` with 0 errors.
- [ ] **No PII Leaks**: Ensure no personal drive letters (`D:\Shaan`, `C:\Users\shrey`) are being committed to public git history.
- [ ] **Clean Working Tree**: Verify working tree is clean once all steps finish.

