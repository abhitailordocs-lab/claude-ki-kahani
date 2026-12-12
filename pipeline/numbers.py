"""Write numbers out as words before voicing, so they are spoken the way a Hinglish speaker says them.

- Years (1900-2099):           2026 -> "twenty-twenty-six"   (how Indians say years in Hinglish)
- Money, percent, big units:   2% -> "two-percent", 83 dollar -> "eighty-three dollar"
- Everyday counts up to 100:   100 raatein -> "sau raatein", 7 log -> "saat log"
- Anything else:               English words

Each number stays ONE word (joined with hyphens) so captions still line up word by word.
Captions keep showing the digits; only the voice hears the words.
"""
from __future__ import annotations

import re

ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
        "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]

HINDI = ("shoonya ek do teen chaar paanch chhah saat aath nau das gyaarah baarah terah chaudah pandrah solah satrah "
         "athaarah unnees bees ikkees baaees teyees chaubees pachchees chhabbees sattaaees atthaaees untees tees "
         "ikattees battees taintees chauntees paintees chhattees saintees adtees untaalees chaalees iktaalees "
         "bayaalees taintaalees chavaalees paintaalees chhiyaalees saintaalees adtaalees unchaas pachaas ikyaavan "
         "baavan tirpan chauvan pachpan chhappan sattaavan atthaavan unsath saath iksath baasath tirsath chaunsath "
         "painsath chhiyaasath sadsath adsath unhattar sattar ikhattar bahattar tihattar chauhattar pachhattar "
         "chhihattar satattar athattar unaasi assi ikyaasi bayaasi tiraasi chauraasi pachaasi chhiyaasi sataasi "
         "athaasi navaasi nabbe ikyaanave baanave tiraanave chauraanave pachaanave chhiyaanave sattaanave "
         "atthaanave ninyaanave sau").split()

ENGLISH_UNITS = ("dollar", "dollars", "percent", "%", "million", "billion", "trillion", "crore", "lakh", "rupees",
                 "rupaye", "k", "tokens", "token", "gb", "mb", "bpm")


def english(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else "-" + ONES[n % 10])
    if n < 1000:
        rest = n % 100
        return ONES[n // 100] + "-hundred" + ("" if rest == 0 else "-" + english(rest))
    for size, name in ((1_000_000_000, "billion"), (1_000_000, "million"), (1000, "thousand")):
        if n >= size:
            rest = n % size
            return english(n // size) + "-" + name + ("" if rest == 0 else "-" + english(rest))
    return str(n)


def year(n: int) -> str:
    hi, lo = divmod(n, 100)
    if lo == 0:
        return english(hi) + "-hundred" if hi != 20 else "two-thousand"
    if hi == 20 and lo < 10:
        return "two-thousand-" + ONES[lo]
    return english(hi) + "-" + english(lo)


ENGLISH_BEFORE = ("episode", "ep", "chapter", "season", "version", "claude", "opus", "sonnet", "haiku", "fable",
                  "mythos", "gpt", "gemini", "model", "number", "no", "page", "level", "asl", "series")

TOKEN = re.compile(r"^([^\d]*?)(\d[\d,]*(?:\.\d+)?)(%?)([^\d]*)$")


def speak(text: str) -> str:
    words = text.split()
    out = []
    for i, w in enumerate(words):
        m = TOKEN.match(w)
        if not m:
            out.append(w)
            continue
        pre, num, pct, post = m.groups()
        nxt = re.sub(r"[^\w%]", "", words[i + 1].lower()) if i + 1 < len(words) else ""
        prv = re.sub(r"[^\w]", "", words[i - 1].lower()) if i > 0 else ""
        if "." in num:
            whole, frac = num.replace(",", "").split(".")
            spoken = english(int(whole)) + "-point-" + "-".join(ONES[int(d)] for d in frac)
        else:
            n = int(num.replace(",", ""))
            if pct:
                spoken = english(n) + "-percent"
            elif 1900 <= n <= 2099 and "," not in num and nxt not in ENGLISH_UNITS:
                spoken = year(n)
            elif nxt in ENGLISH_UNITS or prv in ENGLISH_BEFORE or post.lower().startswith(("k", "m", "b")):
                spoken = english(n)
            elif n <= 100:
                spoken = HINDI[n]
            else:
                spoken = english(n)
        out.append(pre + spoken + post)
    return " ".join(out)
