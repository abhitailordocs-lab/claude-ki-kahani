"""The script format every episode uses, and the checks it must pass."""
from __future__ import annotations

import json
import re
from typing import Literal, Optional

from pydantic import BaseModel, Field, ValidationError

from .common import VIDEO

Speaker = Literal["dadi", "bunty", "dadaji"]
Segment = Literal["cold_open", "recap", "kahani", "kahani_ka_sach", "summary", "cliffhanger"]
Era = Literal["present", "1948", "2016", "2017", "2020", "2021", "2022", "2023", "2024", "2025", "2026"]
Setting = Literal["aangan", "lab", "exit", "city", "montage", "vault", "chalkboard", "timeline", "paper"]
Chhotu = Literal["none", "baby", "kid", "teen", "adult"]
Camera = Literal["push", "pan", "static"]
Music = Literal["auto", "tanpura", "flashback", "montage", "tension", "quiz", "none"]

SETTINGS_HELP = {
    "aangan": "Dadi's courtyard at night, lantern light (present-day scenes)",
    "lab": "a quiet research office at night (inside the company)",
    "exit": "people walking out of a big office building (leaving a company)",
    "city": "city skyline with crowds, billboards or fireworks (public launches, news)",
    "montage": "fast moving background for time-jump montages",
    "vault": "a locked glowing vault (secret or restricted things)",
    "chalkboard": "a chalkboard quiz set (Kahani ka Sach segment)",
    "timeline": "a long horizontal timeline ribbon (history, dates)",
    "paper": "a giant research paper on a desk (papers and ideas)",
}


class Pop(BaseModel):
    word: str
    icon: str


EMOTIONS = ("calm", "warm", "dramatic", "serious", "proud", "smug", "stern", "playful", "joking", "excited",
            "shocked", "curious", "confused", "worried", "suspicious", "eager", "sleepy", "sad", "whisper",
            "laughing", "sighing", "nervous", "angry", "teasing", "neutral")


class Line(BaseModel):
    speaker: Speaker
    emotion: str = "neutral"
    text: str = Field(min_length=1)
    pop: list[Pop] = []
    pause_before: Optional[float] = Field(default=None, ge=0, le=3)  # seconds; leave out for automatic
    voice: Optional[str] = None  # how the voice should read the line (Hindi words in Hindi script); captions use text


class NameCard(BaseModel):
    text: str
    line: int = 0  # index of the line in the scene where the card appears


class Scene(BaseModel):
    id: str
    segment: Segment
    era: Era
    setting: Setting
    chhotu: Chhotu = "none"
    camera: Camera = "static"
    title_card: str = ""
    name_card: Optional[NameCard] = None
    short: bool = False
    music: Music = "auto"
    lines: list[Line] = Field(min_length=1)


class Source(BaseModel):
    title: str
    url: str


class Script(BaseModel):
    episode: int
    title: str
    youtube_title: str = Field(max_length=100)
    description_hook: str
    thumbnail_text: str = Field(max_length=24)
    sources: list[Source] = Field(min_length=1)
    scenes: list[Scene] = Field(min_length=3)


def _norm(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower())


# Icons offered to Claude when it writes a script (all must exist in lucide-react).
ICON_SHORTLIST = """Activity Atom Award Baby BadgeQuestionMark Banknote Bell Bike Book BookOpen Bot Brain BrainCircuit Briefcase
Bug Building Cake Calculator Calendar Camera Car ChartBar ChartLine Cpu Check Clock Cloud Code Coffee Coins Compass
Construction Crown Database DollarSign DoorOpen Download Eye EyeOff Factory Feather FileText Film Fingerprint Flag
FlaskConical Flame Gauge Gem Gift Globe GraduationCap Hammer Handshake HardDrive Heart HeartHandshake Hourglass House
Key Keyboard Landmark Languages Laptop Layers Library Lightbulb Link Lock LockOpen Magnet Mail Map MapPin Medal
MessageSquare MessagesSquare Mic Microscope Moon Mountain Newspaper NotebookPen Package Palette PartyPopper PenTool
Phone Piano PiggyBank Plane Plug Podcast Puzzle Radar Radio Rocket Ruler Scale School Scissors ScrollText Search Send
Server Settings Shield ShieldAlert ShieldCheck ShoppingCart Smartphone Sparkles Sprout Star Store Sun Swords Target
Telescope Terminal ThumbsUp Timer Train TrendingDown TrendingUp Trophy Truck Tv Umbrella University User Users
Wallet Wand Wifi Wrench Zap""".split()


def icon_shortlist() -> list[str]:
    allowed = icon_names()
    return [n for n in ICON_SHORTLIST if not allowed or n in allowed]


def icon_names() -> set[str]:
    p = VIDEO / "src" / "icon-names.json"
    if not p.exists():
        return set()
    return set(json.loads(p.read_text()))


def validate(data: dict) -> tuple[Script | None, list[str]]:
    """Return the parsed script and a list of problems (empty list = good)."""
    try:
        script = Script.model_validate(data)
    except ValidationError as e:
        return None, [f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()]

    problems: list[str] = []
    icons = icon_names()
    words = 0
    for s in script.scenes:
        if s.name_card and not (0 <= s.name_card.line < len(s.lines)):
            problems.append(f"scene {s.id}: name_card.line is out of range")
        for i, ln in enumerate(s.lines):
            words += len(ln.text.split())
            if ln.voice and len(ln.voice.split()) != len(ln.text.split()):
                problems.append(f"scene {s.id} line {i}: voice has {len(ln.voice.split())} words but text has "
                                f"{len(ln.text.split())}; keep them word for word")
            if ln.emotion.lower() not in EMOTIONS:
                problems.append(f"scene {s.id} line {i}: emotion '{ln.emotion}' is not one of {', '.join(EMOTIONS)}")
            tokens = {_norm(w) for w in ln.text.split()}
            for p in ln.pop:
                if not any(t.startswith(_norm(p.word)) for t in tokens if t):
                    problems.append(f"scene {s.id} line {i}: pop word '{p.word}' is not in the line")
                if icons and p.icon not in icons:
                    problems.append(f"scene {s.id} line {i}: icon '{p.icon}' does not exist")
    low = 450 if script.episode == 1 else 700  # Episode 1 is a shorter trailer
    if not low <= words <= 1400:
        problems.append(f"spoken words = {words}; aim for 900 to 1,100")
    if not any(s.segment == "kahani" for s in script.scenes):
        problems.append("no kahani scene")
    return script, problems


def tts_text(text: str) -> str:
    """Text sent to the voice engine: CAPS pop words become normal case so they are not shouted."""
    def fix(m: re.Match) -> str:
        w = m.group(0)
        return w if len(w) <= 3 else w.capitalize()
    return re.sub(r"\b[A-Z][A-Z0-9\-]+\b", fix, text)
