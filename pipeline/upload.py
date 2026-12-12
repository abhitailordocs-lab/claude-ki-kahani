"""Step 8: upload the episode and its Shorts to YouTube, scheduled for the episode's go-live time.

Needs a Google Cloud OAuth client with the YouTube Data API v3 enabled, and a refresh token for the
channel (see README: "Connect YouTube"). Videos from an unaudited API project stay private until the
project passes YouTube's API audit; in that case open YouTube Studio and make each one public.
"""
from __future__ import annotations

import datetime as dt

from .common import build_dir, ep_dir, load_config, publish_datetime, read_json, require_env, set_status, status


def _youtube():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(
        None,
        refresh_token=require_env("YT_REFRESH_TOKEN"),
        client_id=require_env("YT_CLIENT_ID"),
        client_secret=require_env("YT_CLIENT_SECRET"),
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/youtube.upload",
                "https://www.googleapis.com/auth/youtube.force-ssl"],
    )
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def _chapters(tl: dict) -> str:
    names = {"cold_open": "Shuruaat", "recap": "Pichhli baar", "kahani_ka_sach": "Kahani ka Sach",
             "summary": "Summary", "cliffhanger": "Kal kya?"}
    rows, seen = [], set()
    for s in tl["scenes"]:
        label = s["title_card"] or names.get(s["segment"], "Kahani")
        if label in seen:
            continue
        seen.add(label)
        m, sec = divmod(int(s["start"]), 60)
        rows.append(f"{m}:{sec:02d} {label}")
    if rows:
        rows[0] = "0:00" + rows[0][rows[0].find(" "):]
    return "\n".join(rows)


def description(ep: int) -> str:
    cfg = load_config()
    script = read_json(ep_dir(ep) / "script.json")
    tl = read_json(build_dir(ep) / "timeline.json")
    parts = [script["description_hook"], "", "Chapters:", _chapters(tl), "", "Sources:"]
    parts += [f"- {s['title']}: {s['url']}" for s in script["sources"]]
    parts += ["", cfg["channel"]["disclaimer"],
              "Voices are AI-generated. Characters are original. Real people appear only as name cards.",
              "", "#ClaudeKiKahani #AI #Hindi"]
    return "\n".join(parts)[:4900]


def _insert(yt, path: str, title: str, desc: str, publish_at: dt.datetime, cfg: dict) -> str:
    from googleapiclient.http import MediaFileUpload

    body = {
        "snippet": {"title": title[:100], "description": desc, "tags": cfg["channel"]["tags"],
                    "categoryId": cfg["channel"]["category_id"],
                    "defaultLanguage": cfg["channel"]["default_language"],
                    "defaultAudioLanguage": cfg["channel"]["default_language"]},
        "status": {"privacyStatus": "private",
                   "publishAt": publish_at.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
                   "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": True},
    }
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(path, chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return resp["id"]


def _captions(yt, video_id: str, srt_path, lang: str) -> None:
    from googleapiclient.http import MediaFileUpload

    yt.captions().insert(part="snippet", body={"snippet": {"videoId": video_id, "language": lang,
                                                            "name": "Hinglish", "isDraft": False}},
                         media_body=MediaFileUpload(str(srt_path), mimetype="application/octet-stream")).execute()


def _replace_previous(yt, ep: int, when: dt.datetime) -> None:
    """If this episode was already uploaded and has not gone live yet (a fixed script), delete the old upload."""
    old = {k: v for k, v in status(ep).items() if k.endswith("_video_id")}
    if not old:
        return
    if dt.datetime.now(dt.timezone.utc) >= when.astimezone(dt.timezone.utc):
        raise SystemExit(f"Episode {ep} is already live. Fix it in YouTube Studio instead of re-uploading.")
    for key, vid in old.items():
        try:
            yt.videos().delete(id=vid).execute()
            print(f"Replaced the earlier upload {vid} ({key})")
        except Exception as e:
            print(f"Could not delete {vid}: {e}")


def run(ep: int) -> dict:
    cfg = load_config()
    bdir = build_dir(ep)
    script = read_json(ep_dir(ep) / "script.json")
    tl = read_json(bdir / "timeline.json")
    if tl.get("mock"):
        raise SystemExit("This build used mock (silent) voices. Run the voices step without --mock before uploading.")
    yt = _youtube()
    when = publish_datetime(ep, cfg)
    _replace_previous(yt, ep, when)
    vid = _insert(yt, str(bdir / "episode.mp4"), script["youtube_title"], description(ep), when, cfg)
    try:
        from googleapiclient.http import MediaFileUpload
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(bdir / "thumbnail.png"))).execute()
    except Exception as e:  # thumbnails need a verified channel
        print("Thumbnail not set:", e)
    try:
        _captions(yt, vid, bdir / "episode.srt", cfg["channel"]["default_language"])
    except Exception as e:
        print("Captions not uploaded:", e)
    if cfg["channel"].get("playlist_id"):
        yt.playlistItems().insert(part="snippet", body={"snippet": {
            "playlistId": cfg["channel"]["playlist_id"],
            "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()

    result = {"episode_video_id": vid, "publish_at": when.isoformat()}
    for i in (1, 2, 3):
        p = bdir / f"short{i}.mp4"
        if not p.exists():
            continue
        t = f"{script['thumbnail_text'].title()} #Shorts | Claude Ki Kahani Ep {ep}"
        d = f"{script['description_hook']}\n\nPoori kahani: https://youtu.be/{vid}\n\n#Shorts #ClaudeKiKahani"
        result[f"short{i}_video_id"] = _insert(yt, str(p), t, d, when + dt.timedelta(hours=2 * i), cfg)
    set_status(ep, stage="uploaded", **result)
    return result
