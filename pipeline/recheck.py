"""Re-check an approved script's facts against the web a couple of days before it airs.

Scripts are drafted up to 10 days early, and AI news moves fast, so this catches anything that changed
(a corrected date, a renamed product, a new announcement that makes a line out of date).
"""
from __future__ import annotations

import datetime as dt
import json

from .claude_api import ask, extract_json
from .common import ep_dir, load_config, load_roadmap, publish_datetime, read_json, set_status, status, today_ist, write_json

SYSTEM = """You are the fact-checker for a Hindi-English YouTube series about how Anthropic's Claude was built.
Check claims against current, reliable sources found with web search (Anthropic's own pages first, then major news).
Be strict about facts and relaxed about storytelling: jokes, analogies and Dadi's opinions are not claims.
Never invent a source."""

PROMPT = """Today is {today}. Episode {ep} airs on {air}.

These are the lines of the approved script (scene id, line number, speaker, text), its name cards and its sources:
{lines}

Find every factual claim (dates, numbers, names, who did what, what a product does) and check each one.
Flag a claim only if it is wrong, out of date as of today, or not supported by any reliable source.

Return ONLY JSON in a ```json block:
{{
  "episode": {ep},
  "checked_claims": <number>,
  "issues": [
    {{"scene": "s2", "line": 4, "claim": "...", "problem": "what is wrong or changed",
      "suggested_line": "the corrected line in the same Hinglish style", "source_url": "https://..."}}
  ]
}}"""


def run(ep: int) -> dict:
    cfg = load_config()
    script = read_json(ep_dir(ep) / "script.json")
    rows = []
    for s in script["scenes"]:
        for i, ln in enumerate(s["lines"]):
            rows.append(f"{s['id']} | {i} | {ln['speaker']} | {ln['text']}")
        if s.get("name_card"):
            rows.append(f"{s['id']} | name card | {s['name_card']['text']}")
    rows += [f"source | {x['title']} | {x['url']}" for x in script.get("sources", [])]
    text = ask(SYSTEM,
               PROMPT.format(today=today_ist().isoformat(), ep=ep,
                             air=publish_datetime(ep, cfg).strftime("%d %b %Y"), lines="\n".join(rows)),
               cfg["claude"]["research_model"],
               web_search={"type": cfg["claude"]["web_search_tool"], "name": "web_search",
                           "max_uses": cfg["claude"]["max_searches"]})
    return save(ep, extract_json(text))


def save(ep: int, result: dict) -> dict:
    """Store a re-check result (from the API or from a scheduled Claude session) and its readable page."""
    result.setdefault("checked_on", today_ist().isoformat())
    result.setdefault("issues", [])
    write_json(ep_dir(ep) / "recheck.json", result)
    (ep_dir(ep) / "recheck.md").write_text(to_markdown(ep, result), encoding="utf-8")
    set_status(ep, rechecked=result["checked_on"], recheck_issues=len(result["issues"]))
    return result


def to_markdown(ep: int, result: dict) -> str:
    issues = result.get("issues", [])
    out = [f"# Fact re-check: Episode {ep}", "",
           f"Checked {result.get('checked_claims', '?')} claims on {result.get('checked_on')}. "
           f"Issues found: {len(issues)}.", ""]
    for x in issues:
        out += [f"## Scene {x.get('scene')}, line {x.get('line')}",
                f"**Claim:** {x.get('claim')}", f"**Problem:** {x.get('problem')}",
                f"**Suggested line:** {x.get('suggested_line')}", f"**Source:** {x.get('source_url')}", ""]
    if issues:
        out.append("To fix: edit `script.json` for this episode on GitHub and commit to main. "
                   "The video is remade and the scheduled upload is replaced automatically.")
    return "\n".join(out)


def due(days_before: int | None = None) -> list[int]:
    """Approved episodes that air within the re-check window and were not re-checked yet."""
    cfg = load_config()
    days = days_before if days_before is not None else cfg["schedule"].get("recheck_days_before", 2)
    today = today_ist()
    eps = []
    for row in load_roadmap():
        ep = row["ep"]
        if not (ep_dir(ep) / "script.json").exists():
            continue
        air = publish_datetime(ep, cfg).date()
        if today <= air <= today + dt.timedelta(days=days) and not status(ep).get("rechecked"):
            eps.append(ep)
    return eps


if __name__ == "__main__":
    print(json.dumps(due()))
