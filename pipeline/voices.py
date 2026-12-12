"""Step 4: voice every line, get the time of every word, and build the episode audio + timeline.

Real mode uses the ElevenLabs text-to-speech "with-timestamps" endpoint.
Mock mode (--mock) makes silent audio with estimated timings, for testing without spending credits.
"""
from __future__ import annotations

import base64
import re
import shutil
import subprocess
import time
from pathlib import Path

import requests

from .common import VIDEO, build_dir, ep_dir, load_config, read_json, require_env, write_json
from . import sound
from .pronounce import for_voice
from .schema import tts_text, validate

EL_API = "https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps"


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def _duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def _words_from_alignment(al: dict) -> list[dict]:
    chars, starts, ends = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    words, cur, s0, e0 = [], "", None, None
    for c, s, e in zip(chars, starts, ends):
        if c.isspace():
            if cur:
                words.append({"text": cur, "start": s0, "end": e0})
            cur, s0 = "", None
            continue
        if s0 is None:
            s0 = s
        cur += c
        e0 = e
    if cur:
        words.append({"text": cur, "start": s0, "end": e0})
    return words


def _elevenlabs(text: str, speaker: str, cfg: dict, out: Path, prev_text: str, next_text: str) -> list[dict]:
    v = cfg["voices"]["cast"][speaker]
    if not v.get("voice_id"):
        raise SystemExit(f"Set voices.cast.{speaker}.voice_id in config.yaml")
    body = {
        "text": text,
        "model_id": cfg["voices"]["model_id"],
        "voice_settings": {"stability": v["stability"], "similarity_boost": v["similarity_boost"],
                           "style": v.get("style", 0), "use_speaker_boost": True},
        "previous_text": prev_text or None,
        "next_text": next_text or None,
    }
    headers = {"xi-api-key": require_env("ELEVENLABS_API_KEY"), "content-type": "application/json"}
    url = EL_API.format(voice=v["voice_id"]) + f"?output_format={cfg['voices']['output_format']}"
    for attempt in range(4):
        r = requests.post(url, json=body, headers=headers, timeout=300)
        if r.status_code == 429 and attempt < 3:
            time.sleep(15 * (attempt + 1))
            continue
        if r.status_code != 200:
            raise SystemExit(f"ElevenLabs error {r.status_code}: {r.text[:400]}")
        break
    data = r.json()
    out.write_bytes(base64.b64decode(data["audio_base64"]))
    return _words_from_alignment(data.get("alignment") or data["normalized_alignment"])


def _mock(text: str, out: Path) -> list[dict]:
    words, t = [], 0.15
    for w in text.split():
        d = 0.12 + 0.065 * len(_norm(w) or "x")
        words.append({"text": w, "start": round(t, 3), "end": round(t + d, 3)})
        t += d + 0.05
    total = t + 0.15
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "anullsrc=r=44100:cl=mono", "-t", f"{total:.3f}", "-q:a", "9", str(out)], check=True)
    return words


def run(ep: int, mock: bool = False) -> dict:
    cfg = load_config()
    data = read_json(ep_dir(ep) / "script.json")
    script, problems = validate(data)
    if script is None:
        raise SystemExit("Script does not match the format:\n" + "\n".join(problems))
    bdir = build_dir(ep)
    lines_dir = bdir / "lines"
    lines_dir.mkdir(exist_ok=True)

    flat = [(si, li, ln) for si, sc in enumerate(script.scenes) for li, ln in enumerate(sc.lines)]
    gap_line, gap_scene = cfg["voices"]["gap_between_lines"], cfg["voices"]["gap_between_scenes"]

    t = 0.6  # short lead-in before the first line
    tl_lines, tl_scenes, inputs = [], [], []
    scene_start = {}
    for k, (si, li, ln) in enumerate(flat):
        if si not in scene_start:
            if k > 0:
                t += gap_scene - gap_line
            scene_start[si] = t
        spoken = tts_text(ln.text)          # what captions show
        voiced = for_voice(spoken)          # what the voice engine reads (pronunciation fixes)
        path = lines_dir / f"{k:03d}_{ln.speaker}.mp3"
        if mock:
            words = _mock(voiced, path)
        else:
            def ctx(j: int) -> str:
                ok = 0 <= j < len(flat) and flat[j][2].speaker == ln.speaker
                return for_voice(tts_text(flat[j][2].text)) if ok else ""
            words = _elevenlabs(voiced, ln.speaker, cfg, path, ctx(k - 1), ctx(k + 1))
        shown = spoken.split()
        if len(words) == len(shown):        # captions keep the real spelling
            for w, real in zip(words, shown):
                w["text"] = real
        dur = _duration(path)
        abs_words = [{"text": w["text"], "start": round(t + w["start"], 3), "end": round(t + w["end"], 3)} for w in words]
        pops = []
        for p in ln.pop:
            hit = next((w for w in abs_words if _norm(w["text"]).startswith(_norm(p.word))), None)
            if hit:
                pops.append({"word": p.word, "icon": p.icon, "start": hit["start"]})
        tl_lines.append({"scene": si, "index": li, "speaker": ln.speaker, "emotion": ln.emotion,
                         "text": spoken, "start": round(t, 3), "end": round(t + dur, 3),
                         "words": abs_words, "pop": pops})
        inputs.append((path, t))
        t += dur + gap_line
    total = round(t + 1.2, 3)

    n = len(script.scenes)
    bounds = [0.0] + [round(scene_start[si] - gap_scene / 2, 3) for si in range(1, n)] + [total]
    for si, sc in enumerate(script.scenes):
        mine = [l for l in tl_lines if l["scene"] == si]
        card = None
        if sc.name_card:
            ln = mine[sc.name_card.line]
            card = {"text": sc.name_card.text, "start": ln["start"], "end": min(ln["end"] + 2.5, bounds[si + 1])}
        tl_scenes.append({"id": sc.id, "segment": sc.segment, "era": sc.era, "setting": sc.setting,
                          "chhotu": sc.chhotu, "camera": sc.camera, "title_card": sc.title_card,
                          "music": sc.music,
                          "name_card": card, "short": sc.short,
                          "start": bounds[si], "end": bounds[si + 1]})

    # Mix every line onto one voice track at its start time.
    audio = bdir / "voice.mp3"
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for p, _ in inputs:
        cmd += ["-i", str(p)]
    chains = [f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,adelay={int(st * 1000)}:all=1[a{i}]"
              for i, (_, st) in enumerate(inputs)]
    mix = "".join(f"[a{i}]" for i in range(len(inputs)))
    chains.append(f"{mix}amix=inputs={len(inputs)}:normalize=0:dropout_transition=0,apad,atrim=0:{total}[out]")
    cmd += ["-filter_complex", ";".join(chains), "-map", "[out]", "-ac", "2", "-b:a", "192k", str(audio)]
    subprocess.run(cmd, check=True)

    timeline = {"episode": ep, "title": script.title, "thumbnail_text": script.thumbnail_text,
                "fps": cfg["video"]["fps"], "duration": total, "audio": f"ep{ep:03d}/episode.mp3", "mock": mock,
                "scenes": tl_scenes, "lines": tl_lines}

    final = bdir / "episode.mp3"
    if cfg["video"].get("music", True):
        sound.mix(audio, timeline, final)   # music beds, rain, whooshes, pops, ducked under the voices
    else:
        shutil.copy(audio, final)
    pub = VIDEO / "public" / f"ep{ep:03d}"
    pub.mkdir(parents=True, exist_ok=True)
    shutil.copy(final, pub / "episode.mp3")
    write_json(bdir / "timeline.json", timeline)
    return timeline
