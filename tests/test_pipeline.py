"""Offline tests: no API keys needed. Run with  python -m pytest -q  (or  python tests/test_pipeline.py)."""
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import common, render, research, review, run, upload, write_script  # noqa: E402
from pipeline.claude_api import extract_json  # noqa: E402
from pipeline.schema import tts_text, validate  # noqa: E402

EP1 = common.EPISODES / "ep001" / "script.json"


def test_episode1_script_is_valid():
    _, problems = validate(json.loads(EP1.read_text()))
    assert problems == []


def test_tts_text_keeps_acronyms():
    assert tts_text("Itihaas ka sabse bada IPO aur CLAUDE") == "Itihaas ka sabse bada IPO aur Claude"


def test_publish_dates():
    assert common.publish_datetime(1).isoformat() == "2027-01-01T19:00:00+05:30"
    assert common.publish_datetime(100).date() == dt.date(2027, 4, 10)


def test_extract_json_from_fenced_reply():
    assert extract_json('Here it is:\n```json\n{"a": 1}\n```\nDone') == {"a": 1}


def test_next_episode_window(monkeypatch):
    monkeypatch.setattr(run, "today_ist", lambda: dt.date(2026, 12, 13))
    assert run.next_episode() is None            # Episode 2 is due 2 Jan, more than 10 days away
    monkeypatch.setattr(run, "today_ist", lambda: dt.date(2026, 12, 24))
    assert run.next_episode() == 2


def test_draft_with_fake_claude(monkeypatch, tmp_path):
    ep = 99
    d = common.ep_dir(ep)
    try:
        (d / "research.json").write_text(json.dumps({"facts": [
            {"fact": "x", "confidence": "reported", "source_url": "https://example.com"}]}))
        fake = json.loads(EP1.read_text())
        fake["episode"] = ep
        monkeypatch.setattr(write_script, "ask", lambda *a, **k: "```json\n" + json.dumps(fake) + "\n```")
        res = write_script.run(ep)
        assert "spoken words" in " ".join(res["problems"])  # the trailer is short for a normal episode
        md = review.write(ep)
        assert "Facts to double-check" in md and "merge" in md
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_captions_and_description_after_mock_voices():
    tl_path = common.build_dir(1) / "timeline.json"
    if not tl_path.exists():
        return  # run `python -m pipeline.run produce 1 --mock --no-upload` first
    srt = render.captions(1)
    assert srt.startswith("1\n00:00:")
    desc = upload.description(1)
    assert "Sources:" in desc and "0:00" in desc and len(desc) < 5000


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))


# ---------- added: pronunciation, music, re-check, alerts, safe re-upload ----------

from pipeline import notify, pronounce, recheck, sound  # noqa: E402


def test_pronunciation_keeps_word_count():
    text = "Dario Amodei ne Claude ko OpenAI se alag banaya."
    voiced = pronounce.for_voice(text)
    assert "Aa-mo-day" in voiced and "Klawd" in voiced
    assert len(voiced.split()) == len(text.split())


def test_unknown_names_flagged():
    assert pronounce.unknown_names(["Yeh baat Satya Nadella ne kahi, Claude ke baare mein."]) == ["Satya", "Nadella"]


def test_music_bed_choice():
    assert sound.auto_bed({"setting": "aangan", "era": "present", "segment": "cold_open"}) == "tanpura"
    assert sound.auto_bed({"setting": "lab", "era": "2022", "segment": "kahani"}) == "flashback"
    assert sound.auto_bed({"setting": "vault", "era": "2026", "segment": "kahani"}) == "tension"
    assert sound.auto_bed({"setting": "chalkboard", "era": "present", "segment": "kahani_ka_sach"}) == "quiz"


def test_recheck_due_and_report(monkeypatch):
    monkeypatch.setattr(recheck, "today_ist", lambda: dt.date(2026, 12, 31))
    assert 1 in recheck.due()                       # Episode 1 airs 1 Jan, inside the 2-day window
    monkeypatch.setattr(recheck, "today_ist", lambda: dt.date(2026, 12, 20))
    assert recheck.due() == []
    md = recheck.to_markdown(1, {"checked_claims": 12, "checked_on": "2026-12-31", "issues": [
        {"scene": "s5", "line": 7, "claim": "x", "problem": "y", "suggested_line": "z", "source_url": "https://e.com"}]})
    assert "Issues found: 1" in md and "Suggested line" in md


def test_notify_without_secrets_just_prints(monkeypatch):
    for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "NTFY_TOPIC"):
        monkeypatch.delenv(k, raising=False)
    assert notify.send("hello") is False


def test_replace_previous_upload(monkeypatch):
    deleted = []

    class FakeVideos:
        def delete(self, id):
            deleted.append(id)
            return type("R", (), {"execute": lambda self: None})()

    class FakeYT:
        def videos(self):
            return FakeVideos()

    monkeypatch.setattr(upload, "status", lambda ep: {"episode_video_id": "AAA", "short1_video_id": "BBB"})
    future = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=3)
    upload._replace_previous(FakeYT(), 5, future)
    assert deleted == ["AAA", "BBB"]
    past = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)
    import pytest
    with pytest.raises(SystemExit):
        upload._replace_previous(FakeYT(), 5, past)


# ---------- added: expressive delivery and natural pauses ----------

from pipeline import voices  # noqa: E402
from pipeline.schema import Line  # noqa: E402


def _ln(speaker, text, emotion="neutral", pause=None):
    return Line(speaker=speaker, text=text, emotion=emotion, pause_before=pause)


def test_gaps_follow_the_conversation():
    cfg = common.load_config()
    g = voices.gap_before
    assert g(_ln("dadi", "Aur jis race ka darr tha,"), _ln("bunty", "woh shuru ho gayi."), cfg) == 0.05
    assert g(_ln("dadi", "Ek samay ki baat hai...", "dramatic"), _ln("bunty", "Phir?"), cfg) == 0.65
    assert g(_ln("dadi", "Haan."), _ln("bunty", "Kya?!", "shocked"), cfg) == 0.12
    assert g(_ln("dadi", "Haan."), _ln("dadaji", "Remote mere paas hai.", "sleepy"), cfg) == 0.8
    assert g(_ln("dadi", "Haan."), _ln("bunty", "Achha.", pause=1.0), cfg) == 1.0


def test_v3_request_and_tag_stripping():
    v = {"stability": 0.5, "similarity_boost": 0.8, "v3_stability": 0.4}
    body = voices._request("Toh sun.", "eleven_v3", v, "dramatic", "", "")
    assert body["text"] == "[dramatically] Toh sun." and body["voice_settings"] == {"stability": 0.5}
    body2 = voices._request("Toh sun.", "eleven_multilingual_v2", v, "dramatic", "", "")
    assert body2["voice_settings"]["speed"] == 0.92
    words = [{"text": "[dramatically]", "start": 0, "end": 0.1}, {"text": "Toh", "start": 0.2, "end": 0.4},
             {"text": "sun.", "start": 0.4, "end": 0.7}]
    assert [w["text"] for w in voices._strip_tags(words)] == ["Toh", "sun."]


# ---------- added: numbers, Hindi-script voice lines, speed ----------

from pipeline.numbers import speak  # noqa: E402


def test_numbers_spoken_the_hinglish_way():
    assert speak("February 2026 mein") == "February twenty-twenty-six mein"
    assert speak("2005 mein") == "two-thousand-five mein"
    assert speak("phone 2% pe") == "phone two-percent pe"
    assert speak("83 dollar ka") == "eighty-three dollar ka"
    assert speak("100 raatein, 100 kahaniyan.") == "sau raatein, sau kahaniyan."
    assert speak("Woh Episode 21 mein.") == "Woh Episode twenty-one mein."


def test_voice_line_must_match_word_for_word():
    data = json.loads(EP1.read_text())
    data["scenes"][0]["lines"][0]["voice"] = "बहुत छोटा"
    _, problems = validate(data)
    assert any("word for word" in p for p in problems)


def test_spread_keeps_caption_words():
    words = [{"text": "क", "start": 1.0, "end": 1.5}, {"text": "ख", "start": 1.6, "end": 2.0}]
    out = voices._spread(["Toh", "sun", "zara"], words)
    assert [w["text"] for w in out] == ["Toh", "sun", "zara"] and out[0]["start"] == 1.0 and out[-1]["end"] <= 2.0
