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
    {"name": "LeetCode", "url": "https://leetcode.com/{}", "check_url": "https://leetcode.com/{}/"},
    {"name": "CodeChef", "url": "https://www.codechef.com/users/{}", "check_url": "https://www.codechef.com/users/{}"},
    {"name": "Dev.to", "url": "https://dev.to/{}", "check_url": "https://dev.to/{}"},
    {"name": "Gravatar", "url": "https://gravatar.com/{}", "check_url": "https://en.gravatar.com/{}.json"},
    {"name": "Reddit", "url": "https://www.reddit.com/user/{}", "check_url": "https://www.reddit.com/user/{}/about.json"},
    {"name": "HackerRank", "url": "https://www.hackerrank.com/{}", "check_url": "https://www.hackerrank.com/rest/hackers/{}"},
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
    with ThreadPoolExecutor(max_workers=6) as executor:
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
USER_HANDLE = os.getenv("USER_NICKNAME", "user").lower()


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
        "target_name": target_name,
        "target_handle": target_handle,
        "scan_duration_sec": elapsed,
        "risk_level": risk_level,
        "platforms_found": aggregated_platforms,
        "github_intel": github_intel or {"exists": False},
        "has_exposed_email": has_exposed_email
    }


def format_osint_speech_summary(audit: dict) -> str:
    """Formats the OSINT audit into a natural, spoken summary for Priya."""
    found = audit.get("platforms_found", [])
    gh = audit.get("github_intel", {})
    risk = audit.get("risk_level", "LOW")

    unique_platforms = list(dict.fromkeys(p["platform"] for p in found))
    count = len(unique_platforms)

    lines = []
    if count > 0:
        p_str = ", ".join(unique_platforms[:4])
        lines.append(f"I found public profile listings matching your footprint on {count} platforms, including {p_str}.")
    else:
        lines.append("I searched public registries and found minimal exposed profiles for your handle.")

    if gh.get("exists"):
        repo_cnt = gh.get("public_repos", 0)
        lines.append(f"Your GitHub shows {repo_cnt} public repositories.")
        if gh.get("exposed_emails"):
            emails_str = ", ".join(gh["exposed_emails"][:2])
            lines.append(f"Notice: public commit metadata contains exposed email addresses: {emails_str}.")

    lines.append(f"Overall digital exposure risk level is {risk}.")
    return " ".join(lines)
