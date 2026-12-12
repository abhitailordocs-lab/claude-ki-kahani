"""Command line for the whole pipeline.

  python -m pipeline.run next            # which episode should be drafted today (prints the number or nothing)
  python -m pipeline.run draft 2         # research + script + review page for Episode 2
  python -m pipeline.run validate 2      # check a script against the format
  python -m pipeline.run produce 2       # voices + video + Shorts + thumbnail + upload
  python -m pipeline.run produce 2 --mock --no-upload   # test run with silent stand-in voices
  python -m pipeline.run recheck 2       # re-check Episode 2's facts against the web
  python -m pipeline.run recheck-due     # re-check every approved episode airing in the next 2 days
  python -m pipeline.run notify "text"   # send a message to your phone
  python -m pipeline.run report          # weekly analytics report
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys

import json

from . import analytics, notify, recheck, render, research, review, upload, voices, write_script
from .common import ep_dir, load_config, load_roadmap, publish_datetime, read_json, set_status, status, today_ist
from .schema import validate


def drafted_branches() -> set[int]:
    """Episodes that already have a draft/epN branch on GitHub (waiting for review)."""
    import re
    import subprocess
    try:
        out = subprocess.run(["git", "ls-remote", "--heads", "origin", "draft/*"],
                             capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return set()
    return {int(m) for m in re.findall(r"refs/heads/draft/ep0*(\d+)", out)}


def next_episode() -> int | None:
    cfg = load_config()
    window = cfg["schedule"]["draft_window_days"]
    waiting = drafted_branches()
    for row in load_roadmap():
        ep = row["ep"]
        if (ep_dir(ep) / "script.json").exists() or ep in waiting:
            continue
        if publish_datetime(ep, cfg).date() - today_ist() <= dt.timedelta(days=window):
            return ep
        return None
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("next")
    for name in ("draft", "validate", "review"):
        sub.add_parser(name).add_argument("ep", type=int)
    p = sub.add_parser("produce")
    p.add_argument("ep", type=int)
    p.add_argument("--mock", action="store_true", help="silent stand-in voices, no ElevenLabs credits")
    p.add_argument("--no-upload", action="store_true")
    p.add_argument("--frames", help="render only a frame range, e.g. 0-299 (for tests)")
    p.add_argument("--scale", type=float, help="render at a smaller size, e.g. 0.5 (for tests)")
    p.add_argument("--no-shorts", action="store_true")
    sub.add_parser("upload").add_argument("ep", type=int)
    sub.add_parser("report")
    sub.add_parser("recheck").add_argument("ep", type=int)
    sub.add_parser("recheck-due")
    sub.add_parser("due-for-recheck")
    sub.add_parser("recheck-save").add_argument("ep", type=int)
    n = sub.add_parser("notify")
    n.add_argument("message")
    n.add_argument("--urgent", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "next":
        ep = next_episode()
        print(ep if ep else "")
        return 0
    if a.cmd == "draft":
        set_status(a.ep, stage="researching")
        research.run(a.ep)
        set_status(a.ep, stage="scripting")
        res = write_script.run(a.ep)
        review.write(a.ep)
        set_status(a.ep, stage="awaiting_approval", problems=res["problems"])
        print(f"Episode {a.ep} drafted. Problems: {len(res['problems'])}")
        return 0
    if a.cmd == "validate":
        _, problems = validate(read_json(ep_dir(a.ep) / "script.json"))
        print("OK" if not problems else "\n".join(problems))
        return 1 if problems else 0
    if a.cmd == "review":
        print(review.write(a.ep))
        return 0
    if a.cmd == "produce":
        set_status(a.ep, stage="voicing")
        voices.run(a.ep, mock=a.mock)
        set_status(a.ep, stage="rendering")
        outs = render.run(a.ep, frames=a.frames, scale=a.scale, shorts=not a.no_shorts)
        from .common import ROOT
        set_status(a.ep, stage="rendered",
                   outputs={k: str(__import__('pathlib').Path(v).relative_to(ROOT)) for k, v in outs.items()})
        if not a.no_upload:
            import os
            if not os.environ.get("YT_REFRESH_TOKEN"):
                print("YouTube is not connected yet (no YT_REFRESH_TOKEN secret), so the upload was skipped. "
                      "The finished files are in the run's artifacts.")
                return 0
            res = upload.run(a.ep)
            print(res)
        return 0
    if a.cmd == "upload":
        print(upload.run(a.ep))
        return 0
    if a.cmd == "recheck":
        res = recheck.run(a.ep)
        print((ep_dir(a.ep) / "recheck.md").read_text(encoding="utf-8"))
        return 0
    if a.cmd == "due-for-recheck":
        print(json.dumps(recheck.due()))
        return 0
    if a.cmd == "recheck-save":
        res = recheck.save(a.ep, read_json(ep_dir(a.ep) / "recheck.json"))
        print(f"Episode {a.ep}: {len(res.get('issues', []))} issue(s)")
        return 0
    if a.cmd == "recheck-due":
        flagged = []
        for ep in recheck.due():
            res = recheck.run(ep)
            if res.get("issues"):
                flagged.append(ep)
                notify.send(f"Episode {ep} has {len(res['issues'])} fact issue(s) before it airs. "
                            f"See the GitHub issue to fix the script.", urgent=True)
        print(json.dumps(flagged))
        return 0
    if a.cmd == "notify":
        notify.send(a.message, urgent=a.urgent)
        return 0
    if a.cmd == "report":
        print(analytics.run())
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
