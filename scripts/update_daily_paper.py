#!/usr/bin/env python3
"""Add one new, relevant paper to the daily reading log.

Source: Hugging Face Daily Papers (curated, and kinder to rate limits than
arXiv's API). The point is a useful reading queue, not activity for its
own sake:
- only papers not already logged are added;
- papers about agents, LLM systems, evaluation and AI security rank first;
- if nothing new is available, the script exits without changing files,
  so the workflow makes no commit on a no-op day.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT / "daily-ai-paper" / "PAPERS.md"
DATA_PATH = ROOT / "daily-ai-paper" / "papers.json"
API_URL = "https://huggingface.co/api/daily_papers?limit=50"

RELEVANCE_TERMS = {
    "agent": 5,
    "agentic": 5,
    "tool use": 4,
    "prompt injection": 5,
    "security": 4,
    "evaluation": 3,
    "benchmark": 3,
    "llm": 2,
    "language model": 2,
    "reasoning": 2,
    "memory": 2,
    "governance": 3,
    "multi-agent": 5,
    "orchestration": 3,
}


def clean(text: str | None) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def fetch_json(url: str, attempts: int = 3) -> list:
    last_error: Exception | None = None
    for attempt in range(attempts):
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "daily-ai-paper-log/1.0 (GitHub Actions)"},
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            last_error = error
            if attempt < attempts - 1:
                time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Could not fetch daily papers: {last_error}")


def relevance_score(paper: dict) -> int:
    text = f"{paper['title']} {paper.get('keywords', '')}".lower()
    score = sum(weight for term, weight in RELEVANCE_TERMS.items() if term in text)
    return score * 10 + min(int(paper.get("upvotes") or 0), 50)


def fetch_candidates() -> list[dict]:
    papers = []
    for item in fetch_json(API_URL):
        raw = item.get("paper") or {}
        arxiv_id = clean(raw.get("id"))
        title = clean(raw.get("title") or item.get("title"))
        if not arxiv_id or not title:
            continue
        authors = [
            clean(author.get("name"))
            for author in raw.get("authors", [])
            if isinstance(author, dict) and clean(author.get("name"))
        ]
        papers.append(
            {
                "arxiv_id": arxiv_id,
                "title": title,
                "authors": authors,
                "published": clean(raw.get("publishedAt") or item.get("publishedAt")),
                "upvotes": raw.get("upvotes") or 0,
                "keywords": " ".join(raw.get("ai_keywords") or []),
                "url": f"https://arxiv.org/abs/{arxiv_id}",
                "pdf_url": f"https://arxiv.org/pdf/{arxiv_id}",
                "huggingface_url": f"https://huggingface.co/papers/{arxiv_id}",
            }
        )
    papers.sort(key=relevance_score, reverse=True)
    return papers


def load_logged() -> list[dict]:
    if not DATA_PATH.exists():
        return []
    try:
        data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def reading_prompt(paper: dict) -> str:
    text = f"{paper['title']} {paper.get('keywords', '')}".lower()
    if "security" in text or "injection" in text or "governance" in text:
        return "What is the threat model, and would the defence survive an adaptive attacker?"
    if "evaluat" in text or "benchmark" in text:
        return "Is the benchmark measuring the capability it claims, or a convenient proxy?"
    if "agent" in text or "tool" in text:
        return "What fails first when this agent meets a real tool, a stale API, or a hostile input?"
    return "What is the one claim here that would change how I build, if it holds up?"


def render_log(papers: list[dict]) -> str:
    lines = [
        "# Daily AI Paper Log",
        "",
        "One relevant paper a day on agentic AI, LLM systems, evaluation, and",
        "AI security — added automatically at 10:00 IST by GitHub Actions from",
        "Hugging Face Daily Papers. No new paper, no commit.",
        "The log is the point, not the graph.",
        "",
    ]
    for paper in papers:
        authors = ", ".join(paper["authors"][:6])
        if len(paper["authors"]) > 6:
            authors += ", et al."
        lines.extend(
            [
                f"## {paper.get('logged_on', '')} — {paper['title']}",
                "",
                f"- **arXiv:** [{paper['arxiv_id']}]({paper['url']}) · [PDF]({paper['pdf_url']}) · [Hugging Face]({paper['huggingface_url']})",
                f"- **Authors:** {authors}",
                f"- **Published:** {paper['published'][:10]}",
                f"- **Read it asking:** {reading_prompt(paper)}",
                "- **My notes:** _TODO after reading_",
                "",
            ]
        )
    return "\n".join(lines)


def main() -> int:
    logged = load_logged()
    today = datetime.now(timezone.utc).date().isoformat()
    if any(paper.get("logged_on") == today for paper in logged):
        print(f"A paper is already logged for {today}; leaving the log unchanged.")
        return 0
    seen = {paper["arxiv_id"] for paper in logged}
    candidates = fetch_candidates()
    new_paper = next((p for p in candidates if p["arxiv_id"] not in seen), None)
    if new_paper is None:
        print("No new relevant paper found; leaving the log unchanged.")
        return 0

    new_paper["logged_on"] = today
    updated = [new_paper, *logged]
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
    LOG_PATH.write_text(render_log(updated), encoding="utf-8")
    print(f"Added {new_paper['arxiv_id']}: {new_paper['title']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
