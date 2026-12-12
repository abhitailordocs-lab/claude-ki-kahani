"""Mix music beds, ambience and sound effects under the voices.

Music ducks (gets quieter) automatically whenever someone speaks.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from .common import ROOT

AUDIO = ROOT / "assets" / "audio"

# Which bed plays under a scene when the script says music = "auto".
def auto_bed(scene: dict) -> str:
    if scene["setting"] == "chalkboard" or scene["segment"] == "kahani_ka_sach":
        return "quiz"
    if scene["setting"] in ("montage", "city", "timeline"):
        return "montage"
    if scene["setting"] == "vault":
        return "tension"
    if scene["era"] == "present":
        return "tanpura"
    return "flashback"


def asset(name: str) -> Path:
    gen = AUDIO / "generated" / f"{name}.mp3"
    p = gen if gen.exists() else AUDIO / f"{name}.mp3"
    if not p.exists():
        raise SystemExit(f"Missing {p}. Run: python tools/make_sounds.py")
    return p


LEVELS = {"bed": 0.45, "rain": 0.3, "pop": 0.30, "whoosh": 0.45, "hit": 0.55}


def mix(voice: Path, timeline: dict, out: Path) -> Path:
    total = timeline["duration"]
    inputs: list[list[str]] = [["-i", str(voice)]]
    chains: list[str] = []
    music_labels: list[str] = []
    fx_labels: list[str] = []

    def add(path: Path, loop: bool = False) -> int:
        inputs.append((["-stream_loop", "-1"] if loop else []) + ["-i", str(path)])
        return len(inputs) - 1

    for k, sc in enumerate(timeline["scenes"]):
        start, length = sc["start"], max(0.5, sc["end"] - sc["start"])
        bed = sc.get("music") or "auto"
        if bed == "auto":
            bed = auto_bed(sc)
        fade = min(1.2, length / 3)
        if bed != "none":
            i = add(asset(f"bed_{bed}"), loop=True)
            lab = f"m{k}"
            chains.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,atrim=0:{length:.3f},"
                          f"afade=t=in:d={fade:.2f},afade=t=out:st={length - fade:.3f}:d={fade:.2f},"
                          f"volume={LEVELS['bed']},adelay={int(start * 1000)}:all=1[{lab}]")
            music_labels.append(lab)
        if sc["setting"] == "aangan":
            i = add(asset("sfx_rain"), loop=True)
            lab = f"r{k}"
            chains.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,atrim=0:{length:.3f},"
                          f"afade=t=in:d=1,afade=t=out:st={max(0, length - 1):.3f}:d=1,"
                          f"volume={LEVELS['rain']},adelay={int(start * 1000)}:all=1[{lab}]")
            music_labels.append(lab)
        if k > 0:
            i = add(asset("sfx_whoosh"))
            lab = f"w{k}"
            chains.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,volume={LEVELS['whoosh']},"
                          f"adelay={int(max(0, start - 0.5) * 1000)}:all=1[{lab}]")
            fx_labels.append(lab)
        if sc.get("title_card"):
            i = add(asset("sfx_hit"))
            lab = f"h{k}"
            chains.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,volume={LEVELS['hit']},"
                          f"adelay={int((start + 0.2) * 1000)}:all=1[{lab}]")
            fx_labels.append(lab)

    pop_path = asset("sfx_pop")
    for n, p in enumerate(pp for ln in timeline["lines"] for pp in ln["pop"]):
        i = add(pop_path)
        lab = f"p{n}"
        chains.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,volume={LEVELS['pop']},"
                      f"adelay={int(p['start'] * 1000)}:all=1[{lab}]")
        fx_labels.append(lab)

    chains.append("[0:a]aresample=44100,aformat=channel_layouts=mono,asplit=2[v][key]")
    parts = ["[v]"]
    if music_labels:
        chains.append("".join(f"[{x}]" for x in music_labels)
                      + f"amix=inputs={len(music_labels)}:normalize=0:dropout_transition=0[music]")
        chains.append("[music][key]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=450:makeup=1[duck]")
        parts.append("[duck]")
    if fx_labels:
        chains.append("".join(f"[{x}]" for x in fx_labels)
                      + f"amix=inputs={len(fx_labels)}:normalize=0:dropout_transition=0[fx]")
        parts.append("[fx]")
    chains.append("".join(parts) + f"amix=inputs={len(parts)}:normalize=0:dropout_transition=0,"
                  f"apad,atrim=0:{total:.3f},alimiter=limit=0.95[out]")

    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for a in inputs:
        cmd += a
    cmd += ["-filter_complex", ";".join(chains), "-map", "[out]", "-ac", "2", "-b:a", "192k", str(out)]
    subprocess.run(cmd, check=True)
    return out
