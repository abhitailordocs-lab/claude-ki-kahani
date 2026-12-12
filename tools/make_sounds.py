"""Make the show's original music beds and sound effects (no licensed audio needed).

    python tools/make_sounds.py              # synthesise everything into assets/audio/ (free, offline)
    python tools/make_sounds.py --elevenlabs # also generate richer versions with ElevenLabs (uses credits)

The mixer prefers assets/audio/generated/<name>.mp3 when it exists, else assets/audio/<name>.mp3.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "audio"
SR = 32000
rng = np.random.default_rng(7)

SA = 138.59  # C#3: Sa of the drone


def t_axis(sec: float) -> np.ndarray:
    return np.arange(int(sec * SR)) / SR


def pluck(freq: float, sec: float, decay: float, bright: float = 1.0, buzz: float = 0.0) -> np.ndarray:
    """A plucked string: harmonics with decay; `buzz` adds a tanpura-like jawari shimmer."""
    t = t_axis(sec)
    out = np.zeros_like(t)
    for k in range(1, 18):
        f = freq * k
        if f > SR / 2.2:
            break
        amp = (1 / k ** (1.4 - 0.5 * bright))
        shimmer = 1 + buzz * np.sin(2 * np.pi * (0.35 + 0.05 * k) * t + k) * np.minimum(1, t * 2)
        out += amp * shimmer * np.sin(2 * np.pi * f * t) * np.exp(-t * (1 / decay) * (1 + 0.12 * k * (1 - buzz)))
    out *= np.minimum(1, t * 200)
    return out


def place(track: np.ndarray, clip: np.ndarray, at: float, gain: float = 1.0) -> None:
    i = int(at * SR)
    if i >= len(track):
        return
    n = min(len(clip), len(track) - i)
    track[i:i + n] += gain * clip[:n]


def lowpass(x: np.ndarray, hz: float) -> np.ndarray:
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(4, hz, "low", fs=SR, output="sos"), x)


def bandpass(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)


def fit(x: np.ndarray, peak: float = 0.5) -> np.ndarray:
    return x * (peak / (np.max(np.abs(x)) + 1e-9))


def level(x: np.ndarray, rms_db: float = -20.0) -> np.ndarray:
    """Same loudness for every bed: set RMS, then soft-limit the peaks."""
    rms = np.sqrt(np.mean(x ** 2)) + 1e-9
    y = x * (10 ** (rms_db / 20) / rms)
    return np.tanh(y * 1.2) / 1.2


def loopable(x: np.ndarray, fade: float = 1.5) -> np.ndarray:
    """Crossfade the tail into the head so the bed loops without a click."""
    n = int(fade * SR)
    head, tail = x[:n].copy(), x[-n:]
    ramp = np.linspace(0, 1, n)
    x = x[:-n].copy()
    x[:n] = head * ramp + tail * (1 - ramp)
    return x


# ---------- music beds (about 40 s each, loopable) ----------

def bed_tanpura(sec=44.0):
    """Present day, Dadi's courtyard: a tanpura drone (Pa, Sa, Sa, low Sa) plus a soft pad."""
    tr = np.zeros(int(sec * SR))
    cycle = [SA * 1.5 / 2, SA, SA, SA / 2]
    for i, at in enumerate(np.arange(0, sec, 1.15)):
        place(tr, pluck(cycle[i % 4], 4.5, 2.6, 0.6, buzz=0.6), at, 0.8)
    t = t_axis(sec)
    pad = sum(np.sin(2 * np.pi * f * t + p) for f, p in [(SA, 0), (SA * 1.5, 1), (SA * 2.003, 2)])
    tr += 0.12 * pad * (0.6 + 0.4 * np.sin(2 * np.pi * 0.05 * t))
    return level(loopable(lowpass(tr, 5000)))


def bed_flashback(sec=44.0):
    """Flashbacks: a slow, warm pad with soft bells on a pentatonic scale."""
    t = t_axis(sec)
    tr = np.zeros_like(t)
    for f, d in [(SA, 0.0), (SA * 1.5, 0.4), (SA * 2, 0.8), (SA * 2.25, 1.6)]:
        tr += np.sin(2 * np.pi * f * t * (1 + 0.002 * np.sin(2 * np.pi * 0.2 * t + d)))
        tr += 0.5 * np.sin(2 * np.pi * f * 1.004 * t + d)
    tr *= 0.18 * (0.55 + 0.45 * np.sin(2 * np.pi * 0.04 * t - 1.5))
    scale = [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2]
    for i, at in enumerate(np.arange(1.0, sec - 3, 2.9)):
        f = SA * 2 * scale[(i * 3) % len(scale)]
        place(tr, pluck(f, 3, 1.4, 1.4), at, 0.35)
    return level(loopable(lowpass(tr, 4500)))


def tabla(kind: str) -> np.ndarray:
    t = t_axis(0.6)
    if kind == "dha":  # bass drum (bayan) with pitch bend, plus a ring
        f = 90 + 70 * np.exp(-t * 14)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6)
        x += 0.5 * np.sin(2 * np.pi * 520 * t) * np.exp(-t * 12)
    elif kind == "ta":  # sharp treble stroke
        x = (np.sin(2 * np.pi * 610 * t) + 0.4 * np.sin(2 * np.pi * 1230 * t)) * np.exp(-t * 22)
    else:  # "ge": soft bass
        f = 75 + 40 * np.exp(-t * 10)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 8)
    click = rng.normal(0, 1, len(t)) * np.exp(-t * 300) * 0.3
    return x + click


def bed_montage(sec=38.4):
    """Time-jump montages: drone plus a tabla groove at 100 bpm."""
    tr = 0.35 * bed_tanpura(sec + 1.5)[: int(sec * SR)]
    beat = 60 / 100 / 2
    pattern = ["dha", "ge", "ta", "dha", "dha", "ge", "ta", "ta", "dha", "ge", "ta", "dha", "ta", "ge", "ta", "ta"]
    for i, at in enumerate(np.arange(0, sec, beat)):
        place(tr, tabla(pattern[i % 16]), at, 0.55 if pattern[i % 16] != "ge" else 0.4)
    return level(tr)


def bed_tension(sec=40.0):
    """Secrets and vaults: low drone with a slow, uneasy beating."""
    t = t_axis(sec)
    tr = np.sin(2 * np.pi * SA / 2 * t) + 0.7 * np.sin(2 * np.pi * SA / 2 * 1.06 * t) + 0.4 * np.sin(2 * np.pi * SA * t)
    tr *= 0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t) ** 2
    tr += 0.15 * lowpass(rng.normal(0, 1, len(t)), 300)
    return level(loopable(lowpass(tr, 1800)), -21)


def bed_quiz(sec=38.4):
    """Kahani ka Sach: light, playful santoor-like arpeggios at 125 bpm."""
    tr = np.zeros(int(sec * SR))
    scale = [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2, 9 / 4, 5 / 2]
    seq = [0, 2, 4, 5, 4, 2, 3, 1, 0, 2, 4, 7, 6, 4, 3, 2]
    for i, at in enumerate(np.arange(0, sec, 60 / 125 / 2)):
        place(tr, pluck(SA * 2 * scale[seq[i % 16]], 1.2, 0.35, 1.6), at, 0.5)
    for at in np.arange(0, sec, 60 / 125 * 2):
        place(tr, tabla("ge"), at, 0.5)
    return level(tr, -21)


# ---------- sound effects ----------

def sfx_pop():
    t = t_axis(0.18)
    f = 700 + 900 * (1 - np.exp(-t * 40))
    return fit(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 28) * np.minimum(1, t * 400), 0.6)


def sfx_whoosh():
    t = t_axis(1.0)
    env = np.sin(np.pi * np.minimum(1, t / 1.0)) ** 2
    n = rng.normal(0, 1, len(t))
    x = 0.6 * bandpass(n, 300, 1800) + 0.4 * bandpass(n, 1800, 5000) * t
    return fit(x * env, 0.55)


def sfx_hit():
    t = t_axis(1.8)
    f = 48 + 60 * np.exp(-t * 9)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.4)
    crack = lowpass(rng.normal(0, 1, len(t)), 2500) * np.exp(-t * 18)
    return fit(boom + 0.5 * crack, 0.8)


def sfx_rain(sec=24.0):
    t = t_axis(sec)
    n = rng.normal(0, 1, len(t))
    x = 0.7 * bandpass(n, 400, 6000) + 0.3 * lowpass(n, 500)
    for at in rng.uniform(0, sec, int(sec * 25)):
        place(x, rng.normal(0, 1, 120) * np.exp(-np.arange(120) / 25), at, rng.uniform(1, 3))
    return level(loopable(x * (0.8 + 0.2 * np.sin(2 * np.pi * 0.08 * t))), -24)


SOUNDS = {
    "bed_tanpura": bed_tanpura, "bed_flashback": bed_flashback, "bed_montage": bed_montage,
    "bed_tension": bed_tension, "bed_quiz": bed_quiz,
    "sfx_pop": sfx_pop, "sfx_whoosh": sfx_whoosh, "sfx_hit": sfx_hit, "sfx_rain": sfx_rain,
}

# Prompts for the optional ElevenLabs versions (music for beds, sound effects for the rest).
ELEVEN = {
    "bed_tanpura": ("music", "Calm Indian night ambience, tanpura drone in C sharp, soft sitar phrases far away, warm and "
                             "nostalgic, bedtime story mood, no vocals, no drums", 60),
    "bed_flashback": ("music", "Cinematic flashback underscore, gentle strings and santoor, curious and wistful, slow, "
                               "no vocals", 60),
    "bed_montage": ("music", "Upbeat Indian cinematic montage, tabla groove at 100 bpm, strings and sitar riff, sense of "
                             "progress and time passing, no vocals", 60),
    "bed_tension": ("music", "Suspenseful low drone with soft pulses and a distant shehnai, mystery, secret vault, "
                             "no vocals", 60),
    "bed_quiz": ("music", "Playful light Indian quiz show music, pizzicato strings and santoor, cheeky, 125 bpm, "
                          "no vocals", 60),
    "sfx_pop": ("sfx", "Short cartoon pop, bright and soft", 0.5),
    "sfx_whoosh": ("sfx", "Smooth cinematic whoosh transition", 1.2),
    "sfx_hit": ("sfx", "Deep cinematic boom hit with a tabla accent", 2.0),
    "sfx_rain": ("sfx", "Gentle monsoon rain on a terrace at night, distant thunder, loopable", 22),
}


def save(name: str, x: np.ndarray, folder: Path = OUT) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        with wave.open(f.name, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        dst = folder / f"{name}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f.name, "-b:a", "96k", str(dst)], check=True)
    Path(f.name).unlink(missing_ok=True)
    return dst


def eleven(name: str) -> Path:
    import os
    import requests
    kind, prompt, length = ELEVEN[name]
    key = os.environ["ELEVENLABS_API_KEY"]
    if kind == "music":
        r = requests.post("https://api.elevenlabs.io/v1/music", headers={"xi-api-key": key},
                          json={"prompt": prompt, "music_length_ms": int(length * 1000)}, timeout=600)
    else:
        r = requests.post("https://api.elevenlabs.io/v1/sound-generation", headers={"xi-api-key": key},
                          json={"text": prompt, "duration_seconds": length, "prompt_influence": 0.5}, timeout=300)
    if r.status_code != 200:
        raise SystemExit(f"ElevenLabs {kind} error {r.status_code}: {r.text[:300]}")
    dst = OUT / "generated" / f"{name}.mp3"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(r.content)
    return dst


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--elevenlabs", action="store_true")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    for name, fn in SOUNDS.items():
        if a.only and name not in a.only:
            continue
        print("made", save(name, fn()).relative_to(ROOT))
        if a.elevenlabs:
            print("generated", eleven(name).relative_to(ROOT))
    sys.exit(0)
