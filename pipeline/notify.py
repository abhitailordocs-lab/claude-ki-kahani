"""Send a short message to your phone.

Two free options; set either (or both) as GitHub secrets:
  Telegram: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID  (make a bot with @BotFather, then message it once)
  ntfy:     NTFY_TOPIC  (install the ntfy app, subscribe to a long random topic name, e.g. kahani-7f3k9x2q)
With neither set, the message is only printed.
"""
from __future__ import annotations

import os

import requests


def send(message: str, title: str = "Claude Ki Kahani", urgent: bool = False) -> bool:
    sent = False
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if token and chat:
        try:
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                              json={"chat_id": chat, "text": f"{'🚨 ' if urgent else ''}{title}\n{message}",
                                    "disable_web_page_preview": True}, timeout=20)
            sent = sent or r.ok
        except requests.RequestException as e:
            print("Telegram failed:", e)
    topic = os.environ.get("NTFY_TOPIC")
    if topic:
        server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
        try:
            r = requests.post(f"{server}/{topic}", data=message.encode("utf-8"),
                              headers={"Title": title, "Priority": "high" if urgent else "default",
                                       "Tags": "rotating_light" if urgent else "clapper"}, timeout=20)
            sent = sent or r.ok
        except requests.RequestException as e:
            print("ntfy failed:", e)
    print(f"[notify] {title}: {message}")
    return sent
