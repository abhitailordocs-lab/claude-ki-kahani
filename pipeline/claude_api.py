"""Small client for the Claude API (Messages endpoint), with web search support."""
from __future__ import annotations

import json
import re
import time

import requests

from .common import require_env

API = "https://api.anthropic.com/v1/messages"


def ask(system: str, prompt: str, model: str, *, max_tokens: int = 16000,
        web_search: dict | None = None, retries: int = 3) -> str:
    """Send one request and return all text Claude wrote. Handles pause_turn from long web searches."""
    headers = {
        "x-api-key": require_env("ANTHROPIC_API_KEY"),
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    messages: list[dict] = [{"role": "user", "content": prompt}]
    body: dict = {"model": model, "max_tokens": max_tokens, "system": system, "messages": messages}
    if web_search:
        body["tools"] = [web_search]

    texts: list[str] = []
    for _ in range(6):  # pause_turn continuations
        for attempt in range(retries):
            r = requests.post(API, headers=headers, json=body, timeout=600)
            if r.status_code in (429, 500, 502, 503, 529) and attempt < retries - 1:
                time.sleep(20 * (attempt + 1))
                continue
            if r.status_code != 200:
                raise SystemExit(f"Claude API error {r.status_code}: {r.text[:500]}")
            break
        data = r.json()
        texts += [b["text"] for b in data["content"] if b.get("type") == "text"]
        if data.get("stop_reason") != "pause_turn":
            break
        messages.append({"role": "assistant", "content": data["content"]})
    return "".join(texts)


def extract_json(text: str):
    """Pull the JSON object out of Claude's reply (it may sit inside a ```json block)."""
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    raw = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    return json.loads(raw)
