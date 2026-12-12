"""Steps 5 and 6: render the episode, the Shorts and the thumbnail with the Remotion template, plus captions."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .common import VIDEO, build_dir, load_config, read_json, write_json


def _srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def captions(ep: int, offset: float = 0.0, until: float | None = None) -> str:
    """SRT captions, max about 7 words per caption."""
    tl = read_json(build_dir(ep) / "timeline.json")
    out, n = [], 0
    for ln in tl["lines"]:
        words = [w for w in ln["words"] if w["start"] >= offset and (until is None or w["end"] <= until)]
        for i in range(0, len(words), 7):
            chunk = words[i:i + 7]
            if not chunk:
                continue
            n += 1
            out.append(f"{n}\n{_srt_time(chunk[0]['start'] - offset)} --> {_srt_time(chunk[-1]['end'] - offset)}\n"
                       + " ".join(w["text"] for w in chunk) + "\n")
    return "\n".join(out)


def _remotion(args: list[str]) -> None:
    cmd = ["npx", "remotion", *args]
    browser = os.environ.get("REMOTION_BROWSER")
    if browser:
        cmd += [f"--browser-executable={browser}"]
    subprocess.run(cmd, cwd=VIDEO, check=True)


def run(ep: int, *, frames: str | None = None, scale: float | None = None, shorts: bool = True,
        concurrency: int | None = None) -> dict:
    cfg = load_config()
    bdir = build_dir(ep)
    tl = read_json(bdir / "timeline.json")
    props = bdir / "props.json"
    write_json(props, {"timeline": tl})
    extra = []
    if frames:
        extra.append(f"--frames={frames}")
    if scale:
        extra.append(f"--scale={scale}")
    if concurrency:
        extra.append(f"--concurrency={concurrency}")

    outputs = {}
    video = bdir / "episode.mp4"
    _remotion(["render", "src/index.ts", "Episode", str(video), f"--props={props}", *extra])
    outputs["episode"] = str(video)
    (bdir / "episode.srt").write_text(captions(ep), encoding="utf-8")

    thumb = bdir / "thumbnail.png"
    _remotion(["still", "src/index.ts", "Thumbnail", str(thumb), f"--props={props}"])
    outputs["thumbnail"] = str(thumb)

    if shorts and not frames:
        picked = [s for s in tl["scenes"] if s["short"]][: cfg["video"]["shorts_per_episode"]]
        for i, sc in enumerate(picked, 1):
            sp = bdir / f"short{i}.json"
            write_json(sp, {"timeline": tl, "from": sc["start"], "to": min(sc["end"], sc["start"] + 59)})
            out = bdir / f"short{i}.mp4"
            _remotion(["render", "src/index.ts", "Short", str(out), f"--props={sp}", *extra])
            (bdir / f"short{i}.srt").write_text(captions(ep, sc["start"], sc["end"]), encoding="utf-8")
            outputs[f"short{i}"] = str(out)
    return outputs
