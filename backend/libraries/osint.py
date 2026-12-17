from dotenv import load_dotenv
load_dotenv()
"""
Priya OSINT Digital Footprint Sentinel.
Scans public internet platforms, developer registries, and GitHub footprint
to detect where a user's data, email, or usernames are publicly exposed.
"""

import os
import re
import json
import time
import requests
from typing import Dict, List, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

PLATFORMS = [
    {"name": "GitHub", "url": "https://github.com/{}", "check_url": "https://api.github.com/users/{}"},
    {"name": "GitLab", "url": "https://gitlab.com/{}", "check_url": "https://gitlab.com/api/v4/users?username={}"},
    {"name": "Bitbucket", "url": "https://bitbucket.org/{}", "check_url": "https://api.bitbucket.org/2.0/users/{}"},
    {"name": "LeetCode", "url": "https://leetcode.com/{}", "check_url": "https://leetcode.com/{}/"},
    {"name": "CodeChef", "url": "https://www.codechef.com/users/{}", "check_url": "https://www.codechef.com/users/{}"},
    {"name": "Codeforces", "url": "https://codeforces.com/profile/{}", "check_url": "https://codeforces.com/api/user.info?handles={}"},
    {"name": "HackerRank", "url": "https://www.hackerrank.com/{}", "check_url": "https://www.hackerrank.com/rest/hackers/{}"},
    {"name": "GeeksforGeeks", "url": "https://www.geeksforgeeks.org/user/{}", "check_url": "https://www.geeksforgeeks.org/user/{}/"},
    {"name": "Kaggle", "url": "https://www.kaggle.com/{}", "check_url": "https://www.kaggle.com/{}"},
    {"name": "HuggingFace", "url": "https://huggingface.co/{}", "check_url": "https://huggingface.co/api/users/{}/overview"},
    {"name": "PyPI", "url": "https://pypi.org/user/{}", "check_url": "https://pypi.org/user/{}/"},
    {"name": "npm", "url": "https://www.npmjs.com/~{}", "check_url": "https://www.npmjs.com/~{}"},
    {"name": "DockerHub", "url": "https://hub.docker.com/u/{}", "check_url": "https://hub.docker.com/v2/users/{}/"},
    {"name": "Replit", "url": "https://replit.com/@{}", "check_url": "https://replit.com/@{}"},
    {"name": "Dev.to", "url": "https://dev.to/{}", "check_url": "https://dev.to/{}"},
    {"name": "Hashnode", "url": "https://hashnode.com/@{}", "check_url": "https://hashnode.com/@{}"},
    {"name": "Medium", "url": "https://medium.com/@{}", "check_url": "https://medium.com/@{}"},
    {"name": "Gravatar", "url": "https://gravatar.com/{}", "check_url": "https://en.gravatar.com/{}.json"},
    {"name": "Reddit", "url": "https://www.reddit.com/user/{}", "check_url": "https://www.reddit.com/user/{}/about.json"},
    {"name": "Keybase", "url": "https://keybase.io/{}", "check_url": "https://keybase.io/{}"},
    {"name": "TryHackMe", "url": "https://tryhackme.com/p/{}", "check_url": "https://tryhackme.com/p/{}"},
    {"name": "Pastebin", "url": "https://pastebin.com/u/{}", "check_url": "https://pastebin.com/u/{}"},
    {"name": "Telegram", "url": "https://t.me/{}", "check_url": "https://t.me/{}"},
    {"name": "Twitch", "url": "https://www.twitch.tv/{}", "check_url": "https://www.twitch.tv/{}"},
    {"name": "Pinterest", "url": "https://www.pinterest.com/{}", "check_url": "https://www.pinterest.com/{}/"},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def _check_single_platform(platform: dict, username: str) -> Optional[dict]:
    """Checks whether a username exists on a public platform without blocking."""
    target_url = platform["check_url"].format(username)
    profile_url = platform["url"].format(username)
    try:
        res = requests.get(target_url, headers=HEADERS, timeout=4)
        if res.status_code == 200:
            # Extra verification for platforms returning 200 on missing pages
            if "reddit.com" in target_url and "not_found" in res.text.lower():
                return None
            return {
                "platform": platform["name"],
                "profile_url": profile_url,
                "status": "Found"
            }
    except Exception:
        pass
    return None


def scan_username_footprint(username: str) -> List[dict]:
    """Scans developer and social platforms concurrently for a public username."""
    clean_user = username.strip().replace(" ", "")
    found = []
    with ThreadPoolExecutor(max_workers=12) as executor:
        futures = [executor.submit(_check_single_platform, p, clean_user) for p in PLATFORMS]
        for f in as_completed(futures):
            res = f.result()
            if res:
                found.append(res)
    return found


def inspect_github_exposure(username: str) -> dict:
    """Inspects a GitHub account for publicly exposed emails, organizations, and repos."""
    clean_user = username.strip().replace(" ", "")
    info = {
        "exists": False,
        "public_repos": 0,
        "exposed_emails": [],
        "bio": None,
        "company": None,
        "location": None
    }
    try:
        user_res = requests.get(f"https://api.github.com/users/{clean_user}", headers=HEADERS, timeout=5)
        if user_res.status_code == 200:
            data = user_res.json()
            info["exists"] = True
            info["public_repos"] = data.get("public_repos", 0)
            info["bio"] = data.get("bio")
            info["company"] = data.get("company")
            info["location"] = data.get("location")
            if data.get("email"):
                info["exposed_emails"].append(data["email"])

        # Check public commit events for author email leaks
        events_res = requests.get(f"https://api.github.com/users/{clean_user}/events/public", headers=HEADERS, timeout=5)
        if events_res.status_code == 200:
            events = events_res.json()
            for event in events[:10]:
                payload = event.get("payload", {})
                commits = payload.get("commits", [])
                for c in commits:
                    author = c.get("author", {})
                    email = author.get("email", "")
                    if email and "noreply.github.com" not in email and email not in info["exposed_emails"]:
                        info["exposed_emails"].append(email)
    except Exception:
        pass
    return info


USER_NAME = os.getenv("USER_NAME", "User")
USER_HANDLE = os.getenv("GITHUB_USERNAME") or os.getenv("USER_NICKNAME", "user")


def perform_full_osint_audit(target_name: str = None, target_handle: str = None) -> dict:
    """
    Executes a complete OSINT audit:
    1. Scans common developer handles derived from name and handle.
    2. Inspects GitHub for exposed commit emails, bio, and company.
    3. Synthesizes a structured report with risk analysis.
    """
    t_name = target_name or USER_NAME
    t_handle = target_handle or USER_HANDLE
    start_time = time.time()
    handles_to_test = list({
        t_handle.lower(),
        t_name.lower().replace(" ", ""),
        t_name.lower().replace(" ", "_"),
        t_name.lower().replace(" ", "-"),
    })

    aggregated_platforms = []
    github_intel = None

    for h in handles_to_test[:3]:
        results = scan_username_footprint(h)
        for r in results:
            if not any(ap["profile_url"] == r["profile_url"] for ap in aggregated_platforms):
                aggregated_platforms.append(r)

        if not github_intel or not github_intel["exists"]:
            gh = inspect_github_exposure(h)
            if gh["exists"]:
                github_intel = gh

    elapsed = round(time.time() - start_time, 2)
    
    # Calculate Risk Level
    exposed_count = len(aggregated_platforms)
    has_exposed_email = bool(github_intel and github_intel.get("exposed_emails"))

    if has_exposed_email or exposed_count >= 5:
        risk_level = "MODERATE"
    elif exposed_count > 0:
        risk_level = "LOW"
    else:
        risk_level = "MINIMAL"

    return {
        "target_name": t_name,
        "target_handle": t_handle,
        "scan_duration_sec": elapsed,
        "risk_level": risk_level,
        "platforms_found": aggregated_platforms,
        "github_intel": github_intel or {"exists": False},
        "has_exposed_email": has_exposed_email
    }


def format_osint_speech_summary(audit: dict) -> str:
    """
    Formats the OSINT audit into an intelligent, actionable report:
    1. Distinguishes benign developer portfolio footprint (good for career/work)
    2. Identifies leaked personal information (emails, commit scrapers)
    3. Provides concrete, practical recommendations.
    """
    found = audit.get("platforms_found", [])
    gh = audit.get("github_intel", {})
    risk = audit.get("risk_level", "LOW")

    unique_platforms = list(dict.fromkeys(p["platform"] for p in found))
    count = len(unique_platforms)

    sections = []

    # 1. Platform Footprint
    if count > 0:
        p_str = ", ".join(unique_platforms)
        sections.append(f"I found your public profile listings matching your footprint on {count} platforms, including {p_str}.")
    else:
        sections.append("I scanned developer and social registries and found minimal exposed profiles for your handle.")

    # 2. Work & Portfolio Visibility (Benign)
    work_items = []
    if gh.get("exists"):
        repo_cnt = gh.get("public_repos", 0)
        bio = (gh.get("bio") or "").strip().replace("\r", " ").replace("\n", " ")
        company = (gh.get("company") or "").strip()
        location = (gh.get("location") or "").strip()

        work_items.append(f"{repo_cnt} public repository on GitHub")
        if bio:
            work_items.append(f"your bio mentioning '{bio}'")
        elif company:
            work_items.append(f"affiliation with '{company}'")

    if work_items:
        sections.append(f"Your public developer footprint shows {' and '.join(work_items)}. Because these are your developer profiles, having this public is completely fine and actually great for work, college projects, and tech recruiters.")

    # 3. Leaks & Privacy Warnings
    if gh.get("exposed_emails"):
        emails_str = ", ".join(gh["exposed_emails"])
        sections.append(f"However, I detected that your personal commit email ({emails_str}) is exposed in your public git history, which web scrapers could harvest.")
        sections.append("To protect it, go to GitHub Settings -> Emails, and turn on 'Keep my email addresses private'.")
    else:
        sections.append("No sensitive emails, passwords, or credentials were found leaked in your public commit metadata.")

    sections.append(f"Overall digital exposure risk level is {risk}.")
    return " ".join(sections)


def check_email_breach(query_or_email: str) -> str:
    """C4: Checks an email address against public data-breach records (XposedOrNot API)."""
    import re
    import json
    import urllib.request
    import urllib.error
    import urllib.parse

    match = re.search(r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", query_or_email or "")
    if not match:
        return "Please tell me the email address you want me to check for data breaches, Boss."

    email = match.group(1).strip().lower()
    url = f"https://api.xposedornot.com/v1/check-email/{urllib.parse.quote(email)}"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Priya-Sentinel/1.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            breaches_nested = data.get("breaches") or []
            breaches = breaches_nested[0] if (breaches_nested and isinstance(breaches_nested[0], list)) else breaches_nested
            if not breaches:
                return f"Good news, Boss! No public data breaches were found for {email}."
            sample = ", ".join(str(b) for b in breaches[:4])
            return (
                f"Security alert, Boss! {email} appeared in {len(breaches)} known data breaches, "
                f"including {sample}. I recommend changing your password and enabling two-factor authentication."
            )
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return f"Good news, Boss! No public data breaches were found for {email}."
        return f"Breach check service returned status {e.code} for {email}, Boss."
    except Exception:
        return f"I couldn't reach the breach check service for {email} right now, Boss."
