"""Pronunciation fixes: swap tricky words for spellings the voice engine says correctly."""
from __future__ import annotations

import re
from functools import lru_cache

import yaml

from .common import ROOT


@lru_cache
def _load() -> tuple[dict[str, str], set[str]]:
    p = ROOT / "pronunciation.yaml"
    if not p.exists():
        return {}, set()
    d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    aliases = {str(k): str(v) for k, v in (d.get("aliases") or {}).items()}
    bad = [k for k, v in aliases.items() if " " in v.strip()]
    if bad:
        raise SystemExit(f"pronunciation.yaml: keep each alias to one word (no spaces): {bad}")
    return aliases, {str(x).lower() for x in (d.get("known") or [])}


def _split(token: str) -> tuple[str, str, str]:
    m = re.match(r"^([^\w]*)(.*?)([^\w]*)$", token, re.S)
    return m.group(1), m.group(2), m.group(3)


def for_voice(text: str) -> str:
    """Same words, same count, with aliases swapped in (punctuation kept)."""
    aliases, _ = _load()
    out = []
    for tok in text.split():
        pre, core, post = _split(tok)
        out.append(pre + aliases.get(core, core) + post)
    return " ".join(out)


def unknown_names(texts: list[str]) -> list[str]:
    """Capitalised words mid-sentence that have no alias and are not on the known list: worth a listen."""
    aliases, known = _load()
    found: dict[str, None] = {}
    for text in texts:
        words = text.split()
        for i, tok in enumerate(words):
            _, core, _ = _split(tok)
            if not core or not core[0].isupper() or core.isupper() and len(core) <= 3:
                continue
            if i == 0 or words[i - 1].endswith((".", "?", "!", ",")):
                continue
            if core in aliases or core.lower() in known or core.rstrip("'s") in aliases:
                continue
            found[core] = None
    return list(found)
