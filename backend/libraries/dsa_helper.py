"""
DSA Problem Solver & Visualizer (F4)
Generates step-by-step algorithm breakdowns, Big-O time/space complexity analyses,
and Mermaid/ASCII diagrams saved directly to the user's Downloads folder.
"""

import os
import re


def _extract_dsa_topic(query: str) -> str:
    cleaned = re.sub(
        r"^(?:please\s+)?(?:explain\s+and\s+visualize|visualize|solve\s+dsa(?:\s+for)?|explain\s+algorithm|explain|solve)\s+",
        "",
        (query or "").strip(),
        flags=re.IGNORECASE,
    ).strip()
    return cleaned or (query or "").strip()


def solve_and_visualize_dsa(query: str) -> str:
    """Solves/explains a DSA concept, saves a visual Markdown guide to Downloads, and returns a spoken summary."""
    topic = _extract_dsa_topic(query)
    if not topic:
        return "Which data structure or algorithm would you like me to solve and visualize, Boss?"

    spoken_summary = ""
    markdown_guide = ""

    try:
        from engine.apis import call_gemini_llm, call_groq_llm

        sys_prompt = "You are an expert Computer Science & DSA tutor."
        speech_prompt = (
            f"Explain '{topic}' in 2-3 clear spoken sentences including its Time and Space Complexity "
            "(say 'O of N log N' instead of symbols). NO markdown, NO code blocks, NO asterisks."
        )
        guide_prompt = (
            f"Create a clean, structured Markdown study guide for '{topic}' containing:\n"
            "1. Intuition & Step-by-Step Algorithm\n"
            "2. Time & Space Complexity table (Best, Average, Worst)\n"
            "3. A Mermaid flowchart or ASCII diagram visualizing how it works\n"
            "4. Clean Python and C++ implementation\n"
        )

        spoken_summary = call_gemini_llm(sys_prompt, speech_prompt) or call_groq_llm(sys_prompt, speech_prompt) or ""
        markdown_guide = call_gemini_llm(sys_prompt, guide_prompt) or call_groq_llm(sys_prompt, guide_prompt) or ""
    except Exception:
        pass

    if not spoken_summary:
        spoken_summary = f"I prepared a DSA breakdown for {topic}, Boss, though my live LLM connection is currently offline."

    if markdown_guide:
        try:
            downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
            os.makedirs(downloads_dir, exist_ok=True)
            slug = re.sub(r"[^a-z0-9]+", "_", topic.lower()).strip("_")[:40] or "dsa_guide"
            out_path = os.path.join(downloads_dir, f"{slug}_dsa.md")
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(f"# DSA Visual Guide: {topic}\n\n{markdown_guide}\n")
            spoken_summary += f" Visual guide saved to your Downloads folder as {slug}_dsa.md."
        except Exception:
            pass

    return spoken_summary


def generate_latex_assignment(query: str) -> str:
    """F6: Generates a ready-to-compile LaTeX (.tex) assignment/lab report in Downloads (and PDF if pdflatex exists)."""
    import shutil
    import subprocess

    topic = re.sub(
        r"^(?:please\s+)?(?:create|generate|format|write|make)\s+(?:a\s+)?(?:latex\s+)?(?:college\s+)?(?:assignment|lab\s+report|report|document)(?:\s+on|\s+for)?\s+",
        "",
        (query or "").strip(),
        flags=re.IGNORECASE,
    ).strip() or (query or "").strip()

    if not topic:
        return "What topic would you like me to format as a LaTeX assignment, Boss?"

    tex_source = ""
    try:
        from engine.apis import call_groq_llm
        prompt = (
            f"Write a complete, valid, self-contained LaTeX document (\\documentclass{{article}}) for a college "
            f"assignment / lab report on '{topic}'. Include \\usepackage{{amsmath}} and \\usepackage{{listings}}, "
            "a clear \\title and \\maketitle, structured sections (Introduction, Theory/Algorithm, Example/Code, Conclusion). "
            "Output ONLY raw LaTeX code with no markdown fences."
        )
        tex_source = call_groq_llm("You are an expert academic LaTeX formatter.", prompt, max_tokens=1200) or ""
    except Exception:
        pass

    if tex_source:
        tex_source = re.sub(r"^```(?:latex|tex)?\s*", "", tex_source.strip(), flags=re.IGNORECASE)
        tex_source = re.sub(r"\s*```$", "", tex_source.strip())
    else:
        tex_source = (
            "\\documentclass{article}\n\\usepackage{amsmath}\n"
            f"\\title{{{topic}}}\n\\author{{Shreyans Dey}}\n\\begin{{document}}\n\\maketitle\n"
            "\\section{Introduction}\nAssignment draft generated offline.\n\\end{document}\n"
        )

    try:
        downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        os.makedirs(downloads_dir, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "_", topic.lower()).strip("_")[:40] or "assignment"
        tex_path = os.path.join(downloads_dir, f"{slug}_assignment.tex")
        with open(tex_path, "w", encoding="utf-8") as f:
            f.write(tex_source)

        if shutil.which("pdflatex"):
            res = subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", tex_path],
                cwd=downloads_dir,
                capture_output=True,
                text=True,
                timeout=15,
            )
            if res.returncode == 0:
                return f"LaTeX assignment and compiled PDF saved to your Downloads folder as {slug}_assignment.pdf, Boss."

        return f"LaTeX assignment saved to your Downloads folder as {slug}_assignment.tex, Boss."
    except Exception as e:
        return f"Error saving LaTeX assignment: {e}"
