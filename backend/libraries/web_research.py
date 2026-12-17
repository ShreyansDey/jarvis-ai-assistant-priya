"""
Open-Web Search & Dossier Compiler (C1)
Fetches live web search snippets via DuckDuckGo HTML, synthesizes concise spoken
summaries using Gemini/Groq, and optionally saves structured Markdown dossiers.
"""

import os
import re
import html
import urllib.parse
import urllib.request
from typing import List, Dict


def fetch_duckduckgo_results(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    """Scrapes top search titles, URLs, and snippets from DuckDuckGo HTML."""
    results = []
    try:
        encoded = urllib.parse.urlencode({"q": query}).encode("utf-8")
        req = urllib.request.Request(
            "https://html.duckduckgo.com/html/",
            data=encoded,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")

        blocks = re.findall(
            r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>.*?<a[^>]*class="result__snippet"[^>]*>(.*?)</a>',
            raw,
            re.DOTALL,
        )
        for url, title_html, snip_html in blocks[:max_results]:
            title = html.unescape(re.sub(r"<[^>]+>", "", title_html)).strip()
            snippet = html.unescape(re.sub(r"<[^>]+>", "", snip_html)).strip()
            if title and snippet:
                results.append({"title": title, "url": url, "snippet": snippet})
    except Exception:
        pass
    return results


def _clean_topic(query: str) -> str:
    cleaned = re.sub(
        r"^(?:please\s+)?(?:research|compile a dossier on|compile dossier on|dossier on|search the web for|look up online|web search for|find info on)\s+",
        "",
        (query or "").strip(),
        flags=re.IGNORECASE,
    )
    return cleaned.strip() or (query or "").strip()


def compile_web_dossier(query: str, save_report: bool = False) -> str:
    """Fetches live web results and synthesizes a concise intelligence summary."""
    topic = _clean_topic(query)
    if not topic:
        return "What topic would you like me to research, Boss?"

    results = fetch_duckduckgo_results(topic, max_results=5)
    if not results:
        return f"I couldn't reach live web search for '{topic}' right now, Boss."

    snippets_text = "\n".join(
        f"- {r['title']}: {r['snippet']}" for r in results
    )

    summary = ""
    try:
        from engine.apis import call_gemini_llm, call_groq_llm
        prompt = (
            f"Summarize the following live web search results about '{topic}' into 2-3 clear, "
            f"natural spoken sentences with NO markdown, NO bullet points, and NO asterisks:\n\n{snippets_text}"
        )
        summary = call_gemini_llm("You are a sharp intelligence analyst.", prompt) or ""
        if not summary:
            summary = call_groq_llm("You are a sharp intelligence analyst.", prompt) or ""
    except Exception:
        pass

    if not summary:
        summary = f"Here is what I found on {topic}: {results[0]['snippet']}"

    if save_report or "dossier" in (query or "").lower() or "report" in (query or "").lower():
        try:
            downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
            os.makedirs(downloads_dir, exist_ok=True)
            slug = re.sub(r"[^a-z0-9]+", "_", topic.lower()).strip("_")[:40] or "dossier"
            report_path = os.path.join(downloads_dir, f"{slug}_dossier.md")
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(f"# Intelligence Dossier: {topic}\n\n")
                f.write(f"## Executive Summary\n{summary}\n\n## Sources\n")
                for r in results:
                    f.write(f"- [{r['title']}]({r['url']}): {r['snippet']}\n")
            summary += f" Full dossier saved to your Downloads folder as {slug}_dossier.md."
        except Exception:
            pass

    return summary


def run_google_dork(query: str) -> str:
    """C5: Builds targeted search dorks (filetype:pdf, site:edu, etc.), fetches hits, and opens Google."""
    import webbrowser

    raw = (query or "").strip()
    lower = raw.lower()

    operators = []
    if any(k in lower for k in ["pdf", "ebook", "paper", "notes", "syllabus"]):
        operators.append("filetype:pdf")
    if any(k in lower for k in ["edu", "university", "college", "academic"]):
        operators.append("site:edu")
    if "index of" in lower or "directory" in lower:
        operators.append('intitle:"index of"')
    if "github" in lower:
        operators.append("site:github.com")

    if not operators:
        operators.append("filetype:pdf")

    topic = re.sub(
        r"^(?:please\s+)?(?:run\s+)?(?:google\s+dork|dork|find\s+pdf(?:\s+notes)?(?:\s+on)?|find\s+research\s+papers?(?:\s+on)?|search\s+edu(?:\s+sites)?(?:\s+for)?)\s+",
        "",
        raw,
        flags=re.IGNORECASE,
    ).strip() or raw

    dork_query = f"{' '.join(operators)} {topic}".strip()
    try:
        webbrowser.open(f"https://www.google.com/search?q={urllib.parse.quote(dork_query)}")
    except Exception:
        pass

    results = fetch_duckduckgo_results(dork_query, max_results=3)
    if results:
        titles = "; ".join(r["title"] for r in results[:3])
        return f"Executed dork '{dork_query}' in your browser, Boss. Top matches: {titles}."
    return f"Opened Google dork '{dork_query}' in your browser, Boss."
