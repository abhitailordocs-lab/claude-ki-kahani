"""Shared paths, config and roadmap helpers."""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
EPISODES = ROOT / "episodes"
VIDEO = ROOT / "video"
REPORTS = ROOT / "reports"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

SPEAKERS = ("dadi", "bunty", "dadaji")


def load_config() -> dict:
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_roadmap() -> list[dict]:
    with open(ROOT / "roadmap.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["ep"] = int(r["ep"])
    return rows


def roadmap_row(ep: int) -> dict:
    for r in load_roadmap():
        if r["ep"] == ep:
            return r
    raise SystemExit(f"Episode {ep} is not in roadmap.csv")


def ep_dir(ep: int) -> Path:
    d = EPISODES / f"ep{ep:03d}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def build_dir(ep: int) -> Path:
    d = ep_dir(ep) / "build"
    d.mkdir(parents=True, exist_ok=True)
    return d


def read_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def publish_datetime(ep: int, cfg: dict | None = None) -> dt.datetime:
    """When episode `ep` goes live, as an aware datetime in IST."""
    cfg = cfg or load_config()
    start = dt.date.fromisoformat(cfg["schedule"]["start_date"])
    hh, mm = (int(x) for x in cfg["schedule"]["publish_time_ist"].split(":"))
    day = start + dt.timedelta(days=ep - 1)
    return dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=IST)


def today_ist() -> dt.date:
    return dt.datetime.now(IST).date()


def status(ep: int) -> dict:
    p = ep_dir(ep) / "status.json"
    return read_json(p) if p.exists() else {}


def set_status(ep: int, **fields) -> dict:
    s = status(ep)
    s.update(fields)
    s["updated"] = dt.datetime.now(IST).isoformat(timespec="seconds")
    write_json(ep_dir(ep) / "status.json", s)
    return s


def require_env(name: str) -> str:
    v = os.environ.get(name, "").strip()
    if not v:
        raise SystemExit(f"Missing environment variable {name}. Set it locally or as a GitHub Actions secret.")
    return v
