"""Step 1: build the research pack (dated facts with sources) for one episode."""
from __future__ import annotations

from .claude_api import ask, extract_json
from .common import ep_dir, load_config, roadmap_row, today_ist, write_json

SYSTEM = """You are the fact researcher for a Hindi-English YouTube series that tells the true story of how Anthropic's Claude was built.
Accuracy matters more than anything. Use web search. Prefer primary sources: anthropic.com announcements and research pages,
arxiv papers, official model cards and system cards, and the founders' own interviews. Use major news outlets for events Anthropic
did not announce itself. Never use content farms, SEO blogs or AI-written summary sites as a source.
Never invent a fact, date, number or quote."""

PROMPT = """Episode {ep}: "{title}"
Season: {season}. Era: {era}.
Topic: {topic}
Today's date: {today}

Research this topic and return ONLY a JSON object in a ```json block, in this shape:
{{
  "episode": {ep},
  "summary": "3-4 sentences: what happened and why it matters in Claude's story",
  "facts": [
    {{"fact": "one plain sentence", "date": "YYYY-MM-DD or YYYY-MM or YYYY", "source_title": "...", "source_url": "https://...",
      "confidence": "confirmed | reported | single_source"}}
  ],
  "quotes": [
    {{"speaker": "real person's name", "quote": "exact published words, under 25 words", "source_url": "https://..."}}
  ],
  "explainer": "how the idea or technology works, in simple terms a 19-year-old would follow (if the topic has one)",
  "funny_angles": ["true, odd or human details that would make a good joke"],
  "avoid": ["claims that are commonly repeated but wrong or unverified"]
}}

Give 10 to 20 facts. Mark "confirmed" only when a primary source or two independent reliable outlets state it.
Quotes must be verbatim from the source; leave the list empty if none is reliable."""


def run(ep: int) -> dict:
    cfg = load_config()
    row = roadmap_row(ep)
    text = ask(
        SYSTEM,
        PROMPT.format(ep=ep, title=row["title"], season=row["season"], era=row["era"],
                      topic=row["topic"], today=today_ist().isoformat()),
        cfg["claude"]["research_model"],
        web_search={"type": cfg["claude"]["web_search_tool"], "name": "web_search",
                    "max_uses": cfg["claude"]["max_searches"]},
    )
    pack = extract_json(text)
    write_json(ep_dir(ep) / "research.json", pack)
    return pack
