"""Step 9: weekly report from YouTube Analytics, summarised by Claude."""
from __future__ import annotations

import datetime as dt
import json

from .claude_api import ask
from .common import REPORTS, load_config, today_ist


def _analytics():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    from .common import require_env
    creds = Credentials(None, refresh_token=require_env("YT_REFRESH_TOKEN"), client_id=require_env("YT_CLIENT_ID"),
                        client_secret=require_env("YT_CLIENT_SECRET"), token_uri="https://oauth2.googleapis.com/token",
                        scopes=["https://www.googleapis.com/auth/yt-analytics.readonly",
                                "https://www.googleapis.com/auth/youtube.readonly"])
    return build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False), \
        build("youtube", "v3", credentials=creds, cache_discovery=False)


def run() -> str:
    cfg = load_config()
    ya, yt = _analytics()
    end = today_ist()
    week = ya.reports().query(ids="channel==MINE", startDate=(end - dt.timedelta(days=7)).isoformat(),
                              endDate=end.isoformat(), dimensions="video", sort="-views", maxResults=50,
                              metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,"
                                      "subscribersGained,likes,comments").execute()
    year = ya.reports().query(ids="channel==MINE", startDate=(end - dt.timedelta(days=365)).isoformat(),
                              endDate=end.isoformat(), metrics="estimatedMinutesWatched,subscribersGained").execute()
    ids = [r[0] for r in week.get("rows", [])]
    titles = {}
    for i in range(0, len(ids), 50):
        for it in yt.videos().list(part="snippet", id=",".join(ids[i:i + 50])).execute().get("items", []):
            titles[it["id"]] = it["snippet"]["title"]
    cols = [c["name"] for c in week.get("columnHeaders", [])]
    rows = [dict(zip(cols, r), title=titles.get(r[0], r[0])) for r in week.get("rows", [])]
    minutes_year = (year.get("rows") or [[0, 0]])[0][0]

    data = {"week_ending": end.isoformat(), "videos": rows,
            "watch_hours_last_365_days": round(minutes_year / 60, 1),
            "ypp_target_watch_hours": 8000}
    import os
    if not os.environ.get("ANTHROPIC_API_KEY"):
        best = sorted(rows, key=lambda r: r.get("averageViewPercentage", 0), reverse=True)
        lines = [f"Watch hours, last 365 days: {data['watch_hours_last_365_days']} of 8,000 needed.", "",
                 "| Video | Views | Avg % watched | Subs gained |", "| --- | --- | --- | --- |"]
        lines += [f"| {r['title']} | {r.get('views', 0)} | {r.get('averageViewPercentage', 0):.0f}% | "
                  f"{r.get('subscribersGained', 0)} |" for r in best]
        summary = "\n".join(lines)
    else:
      summary = ask(
        "You are the analyst for a daily Hinglish YouTube series. Be specific and brief.",
        "Here is last week's YouTube data as JSON:\n" + json.dumps(data, ensure_ascii=False) +
        "\n\nWrite a short report in plain English: 1) the headline number and progress toward 8,000 watch hours, "
        "2) the 3 best and 3 weakest episodes by average view percentage and what they had in common, "
        "3) three concrete changes for next week's scripts (hooks, length, topics, Shorts). Max 250 words.",
        cfg["claude"]["report_model"], max_tokens=2000)
    REPORTS.mkdir(exist_ok=True)
    path = REPORTS / f"{end.isoformat()}.md"
    path.write_text(f"# Weekly report, week ending {end.isoformat()}\n\n{summary}\n", encoding="utf-8")
    (REPORTS / f"{end.isoformat()}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)
