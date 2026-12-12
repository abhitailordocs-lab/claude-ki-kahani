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
from .numbers import speak as spoken_numbers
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


# How each line's emotion is delivered. v3 reads the [tag] as a performance cue and does not speak it.
EMOTION_TAGS = {
    "calm": "[calmly]", "warm": "[warmly]", "dramatic": "[dramatically]", "serious": "[seriously]",
    "proud": "[proudly]", "smug": "[smugly]", "stern": "[sternly]", "playful": "[playfully]",
    "joking": "[jokingly]", "excited": "[excited]", "shocked": "[shocked]", "curious": "[curious]",
    "confused": "[confused]", "worried": "[worried]", "suspicious": "[suspiciously]", "eager": "[eagerly]",
    "sleepy": "[sleepy]", "sad": "[sadly]", "whisper": "[whispers]", "laughing": "[laughing]",
    "sighing": "[sighs]", "nervous": "[nervously]", "angry": "[angrily]", "teasing": "[teasingly]",
}
# Speaking speed per emotion for models that take a speed setting (not v3, which paces from the tag).
EMOTION_SPEED = {"dramatic": 0.92, "serious": 0.94, "warm": 0.95, "calm": 0.95, "sad": 0.9, "sleepy": 0.88,
                 "excited": 1.08, "joking": 1.05, "playful": 1.05, "shocked": 1.06, "eager": 1.06}


def _is_v3(model: str) -> bool:
    return model.startswith("eleven_v3")


def _strip_tags(words: list[dict]) -> list[dict]:
    """Drop [audio tag] tokens from the word list so only spoken words remain."""
    out, inside = [], False
    for w in words:
        t = w["text"]
        if t.startswith("["):
            inside = True
        if not inside:
            out.append(w)
        if t.endswith("]") or t.endswith("]:"):
            inside = False
    return out


def _request(text: str, model: str, v: dict, emotion: str, prev_text: str, next_text: str) -> dict:
    if _is_v3(model):
        tag = EMOTION_TAGS.get(emotion.lower(), "")
        stab = v.get("v3_stability", 0.5)
        stab = min((0.0, 0.5, 1.0), key=lambda x: abs(x - stab))   # v3 takes Creative / Natural / Robust
        return {"text": f"{tag} {text}".strip(), "model_id": model, "voice_settings": {"stability": stab}}
    settings = {"stability": v["stability"], "similarity_boost": v["similarity_boost"],
                "style": v.get("style", 0), "use_speaker_boost": True,
                "speed": EMOTION_SPEED.get(emotion.lower(), 1.0)}
    return {"text": text, "model_id": model, "voice_settings": settings,
            "previous_text": prev_text or None, "next_text": next_text or None}


def _elevenlabs(text: str, speaker: str, emotion: str, cfg: dict, out: Path,
                prev_text: str, next_text: str) -> list[dict]:
    v = cfg["voices"]["cast"][speaker]
    if not v.get("voice_id"):
        raise SystemExit(f"Set voices.cast.{speaker}.voice_id in config.yaml")
    headers = {"xi-api-key": require_env("ELEVENLABS_API_KEY"), "content-type": "application/json"}
    url = EL_API.format(voice=v["voice_id"]) + f"?output_format={cfg['voices']['output_format']}"
    models = [cfg["voices"]["model_id"]]
    if cfg["voices"].get("fallback_model_id") and cfg["voices"]["fallback_model_id"] not in models:
        models.append(cfg["voices"]["fallback_model_id"])
    last = ""
    for model in models:
        body = _request(text, model, v, emotion, prev_text, next_text)
        for attempt in range(4):
            r = requests.post(url, json=body, headers=headers, timeout=300)
            if r.status_code == 429 and attempt < 3:
                time.sleep(15 * (attempt + 1))
                continue
            break
        if r.status_code == 200:
            data = r.json()
            out.write_bytes(base64.b64decode(data["audio_base64"]))
            words = _words_from_alignment(data.get("alignment") or data["normalized_alignment"])
            return _strip_tags(words) if _is_v3(model) else words
        last = f"ElevenLabs error {r.status_code} with {model}: {r.text[:400]}"
        if r.status_code in (401, 402, 403):   # key, plan or voice problems: another model will not help
            break
        print(last, "- trying the fallback model")
    raise SystemExit(last)


def _trim(path: Path, words: list[dict], tempo: float = 1.0) -> list[dict]:
    """Cut the dead air before the first word and after the last one (so pauses come only from the timeline),
    and change the character's speaking speed without changing their pitch."""
    if not words:
        return words
    head = max(0.0, words[0]["start"] - 0.04)
    end = words[-1]["end"] + 0.12
    if head < 0.03 and end >= _duration(path) - 0.05 and abs(tempo - 1) < 0.005:
        return words
    tmp = path.with_suffix(".trim.mp3")
    af = ["-af", f"atempo={tempo:.3f}"] if abs(tempo - 1) >= 0.005 else []
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-ss", f"{head:.3f}", "-to", f"{end:.3f}",
                    *af, "-c:a", "libmp3lame", "-q:a", "2", str(tmp)], check=True)
    tmp.replace(path)
    return [{"text": w["text"], "start": round((w["start"] - head) / tempo, 3),
             "end": round((w["end"] - head) / tempo, 3)} for w in words]


def _spread(shown: list[str], words: list[dict]) -> list[dict]:
    """Caption words differ from what was voiced (a Hindi-script voice line): spread the caption words over the
    spoken time, in proportion to their length."""
    if not words or not shown:
        return words
    t0, t1 = words[0]["start"], words[-1]["end"]
    total = sum(len(w) + 1 for w in shown)
    out, t = [], t0
    for w in shown:
        d = (t1 - t0) * (len(w) + 1) / total
        out.append({"text": w, "start": round(t, 3), "end": round(t + d * 0.92, 3)})
        t += d
    return out


def gap_before(prev, cur, cfg: dict) -> float:
    """Pause before a line, like a real conversation: quick replies, cut-ins, beats before punchlines,
    and long pauses only after dramatic or trailing lines. A line's own pause_before always wins."""
    if cur.pause_before is not None:
        return cur.pause_before
    base = cfg["voices"].get("gap_between_lines", 0.25)
    p = prev.text.strip()
    pe, ce = prev.emotion.lower(), cur.emotion.lower()
    if p.endswith((",", "-", "\u2014")):          # the next speaker finishes the sentence
        return 0.05
    if cur.speaker == "dadaji":                    # comic beat before Dadaji wakes up
        return 0.8
    if p.endswith(("...", "\u2026")) or pe in ("dramatic", "serious", "sad"):
        return 0.65
    if ce in ("shocked", "excited", "eager"):      # quick reactions
        return 0.12
    if prev.speaker == cur.speaker:
        return 0.3
    if ce in ("smug", "stern", "teasing") and len(cur.text.split()) <= 12:
        return 0.45                                # a small beat before a punchline
    if p.endswith("?"):
        return 0.28
    return base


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
    gap_scene = cfg["voices"]["gap_between_scenes"]

    t = 0.6  # short lead-in before the first line
    tl_lines, tl_scenes, inputs = [], [], []
    scene_start = {}
    for k, (si, li, ln) in enumerate(flat):
        if si not in scene_start:
            if k > 0:
                t += gap_scene
            scene_start[si] = t
        elif k > 0:
            t += gap_before(flat[k - 1][2], ln, cfg)
        spoken = tts_text(ln.text)          # what captions show
        # what the voice engine reads: the line's own voice version if it has one (Hindi words in Hindi script),
        # with numbers written out as words and pronunciation fixes applied
        voiced = for_voice(spoken_numbers(tts_text(ln.voice) if ln.voice else spoken))
        path = lines_dir / f"{k:03d}_{ln.speaker}.mp3"
        if mock:
            words = _mock(voiced, path)
        else:
            def ctx(j: int) -> str:
                ok = 0 <= j < len(flat) and flat[j][2].speaker == ln.speaker
                return for_voice(tts_text(flat[j][2].text)) if ok else ""
            words = _elevenlabs(voiced, ln.speaker, ln.emotion, cfg, path, ctx(k - 1), ctx(k + 1))
            words = _trim(path, words, cfg["voices"]["cast"][ln.speaker].get("tempo", 1.0))
        shown = spoken.split()
        if len(words) == len(shown):        # captions keep the real spelling
            for w, real in zip(words, shown):
                w["text"] = real
        else:
            words = _spread(shown, words)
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
        t += dur
    total = round(t + 1.5, 3)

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
