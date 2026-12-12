"""Turn a script into a readable review page (used as the pull request body)."""
from __future__ import annotations

from .common import ep_dir, publish_datetime, read_json
from .pronounce import unknown_names
from .schema import validate


def render_markdown(ep: int) -> str:
    data = read_json(ep_dir(ep) / "script.json")
    script, problems = validate(data)
    research_path = ep_dir(ep) / "research.json"
    research = read_json(research_path) if research_path.exists() else {}
    out = [f"# Episode {ep}: {data.get('title', '')}", ""]
    out.append(f"**Goes live:** {publish_datetime(ep).strftime('%a %d %b %Y, %H:%M IST')}  ")
    out.append(f"**YouTube title:** {data.get('youtube_title', '')}  ")
    out.append(f"**Thumbnail text:** {data.get('thumbnail_text', '')}")
    out.append("")
    if problems:
        out.append("## Automatic checks found problems")
        out += [f"- {p}" for p in problems]
        out.append("")
    flagged = [f for f in research.get("facts", []) if f.get("confidence") != "confirmed"]
    if flagged:
        out.append("## Facts to double-check (not fully confirmed)")
        out += [f"- {f['fact']} ([source]({f['source_url']}))" for f in flagged]
        out.append("")
    if research.get("avoid"):
        out.append("## Claims the research says to avoid")
        out += [f"- {a}" for a in research["avoid"]]
        out.append("")
    names = unknown_names([ln["text"] for s in data.get("scenes", []) for ln in s["lines"]])
    if names:
        out.append("## Names the voices have not said before")
        out.append("Listen for these in the final video. If one sounds wrong, add it to `pronunciation.yaml`: "
                   + ", ".join(names))
        out.append("")
    out.append("## Script")
    words = 0
    for s in data.get("scenes", []):
        head = f"### {s['id']} · {s['segment']} · {s['era']} · {s['setting']}"
        if s.get("short"):
            head += " · SHORT"
        out.append(head)
        if s.get("name_card"):
            out.append(f"*Name card: {s['name_card']['text']}*")
        for ln in s["lines"]:
            words += len(ln["text"].split())
            out.append(f"**{ln['speaker'].capitalize()}** ({ln.get('emotion', '')}): {ln['text']}")
            out.append("")
    out.append(f"*{words} spoken words, about {words / 150:.1f} minutes.*")
    out.append("")
    out.append("## Sources")
    out += [f"- [{s['title']}]({s['url']})" for s in data.get("sources", [])]
    out.append("")
    out.append("---")
    out.append("To approve: edit `script.json` in this pull request if needed, then **merge**. "
               "Merging makes the voices, video, Shorts and thumbnail, and schedules the upload.")
    return "\n".join(out)


def write(ep: int) -> str:
    md = render_markdown(ep)
    (ep_dir(ep) / "review.md").write_text(md, encoding="utf-8")
    return md
