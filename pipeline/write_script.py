"""Step 2: draft the episode script from the research pack, in the fixed format."""
from __future__ import annotations

import json

from .claude_api import ask, extract_json
from .common import ROOT, ep_dir, load_config, read_json, roadmap_row, write_json
from .schema import SETTINGS_HELP, icon_shortlist, validate

SYSTEM = "You write scripts for Claude Ki Kahani, a Hinglish animated YouTube series. Follow the style guide exactly.\n\n"

PROMPT = """Write the script for Episode {ep}: "{title}" (season {season}, era {era}).
Topic: {topic}

## Research pack (the ONLY facts you may use)
{research}

## Previous episode (for the recap line)
{previous}

## Output format
Return ONLY a JSON object in a ```json block with this shape:
{{
  "episode": {ep},
  "title": "{title}",
  "youtube_title": "curiosity hook in Hinglish, max 90 characters, ending with ' | Claude Ki Kahani Ep {ep}'",
  "description_hook": "2-3 sentences in Hinglish for the YouTube description",
  "thumbnail_text": "2-4 word hook in CAPS, max 24 characters",
  "sources": [{{"title": "...", "url": "..."}}],
  "scenes": [
    {{
      "id": "s1", "segment": "cold_open|recap|kahani|kahani_ka_sach|summary|cliffhanger",
      "era": "present|1948|2016|2017|2020|2021|2022|2023|2024|2025|2026",
      "setting": "one of the settings below",
      "chhotu": "none|baby|kid|teen|adult",
      "camera": "push|pan|static",
      "title_card": "short on-screen label such as a year, or empty",
      "name_card": null or {{"text": "Name, role | Source: ...", "line": <index of the line where the card shows>}},
      "short": true or false,
      "music": "auto|tanpura|flashback|montage|tension|quiz|none (auto picks from setting and era)",
      "lines": [{{"speaker": "dadi|bunty|dadaji", "emotion": "one emotion from the style guide's Delivery list",
                 "text": "spoken Hinglish line, pop words in CAPS",
                 "voice": "the same words word for word, Hindi words in Devanagari, English words in English",
                 "pause_before": "(optional, 0.5 to 1.0 seconds, only for a big reveal or punchline)",
                 "pop": [{{"word": "the CAPS word in lowercase", "icon": "an icon name from the list"}}]}}]
    }}
  ]
}}

Rules:
- Settings: {settings}
- Use present-era scenes for Dadi and Bunty talking, and flashback eras for the story itself.
- Chhotu's age must match the era: 2022 baby, 2023 kid, 2024-2025 teen, 2026 adult, none before 2022.
- Mark exactly 2 scenes with "short": true: the two moments that work alone as 30-50 second vertical clips.
- Every pop word must appear in its line in CAPS. 25 to 40 pop words in total.
- Icons must come from this list (pick the closest meaning): {icons}
- Put every source you used from the research pack in "sources".
- Numbers are written so they are spoken naturally (for example "83 dollar", not "$83").
"""

FIX = """Your script had these problems:
{problems}
Return the full corrected JSON in a ```json block."""


def run(ep: int) -> dict:
    cfg = load_config()
    row = roadmap_row(ep)
    research = read_json(ep_dir(ep) / "research.json")
    prev_path = ep_dir(ep - 1) / "script.json" if ep > 1 else None
    previous = "This is Episode 1; skip the recap."
    if prev_path and prev_path.exists():
        prev = read_json(prev_path)
        previous = f"Episode {ep - 1}: {prev['title']}. {prev.get('description_hook', '')}"

    common_icons = icon_shortlist()
    system = SYSTEM + (ROOT / "style_guide.md").read_text(encoding="utf-8")
    prompt = PROMPT.format(
        ep=ep, title=row["title"], season=row["season"], era=row["era"], topic=row["topic"],
        research=json.dumps(research, ensure_ascii=False, indent=1), previous=previous,
        settings="; ".join(f"{k} = {v}" for k, v in SETTINGS_HELP.items()),
        icons=", ".join(common_icons) if common_icons else "(any Lucide icon name in PascalCase)",
    )
    model = cfg["claude"]["script_model"]
    text = ask(system, prompt, model)
    data = extract_json(text)
    _, problems = validate(data)
    if problems:  # one repair round
        text = ask(system, prompt + "\n\n## Your first draft\n```json\n" + json.dumps(data, ensure_ascii=False)
                   + "\n```\n\n" + FIX.format(problems="\n".join(f"- {p}" for p in problems)), model)
        data = extract_json(text)
        _, problems = validate(data)
    write_json(ep_dir(ep) / "script.json", data)
    if problems:
        (ep_dir(ep) / "script_problems.txt").write_text("\n".join(problems), encoding="utf-8")
    return {"problems": problems}
