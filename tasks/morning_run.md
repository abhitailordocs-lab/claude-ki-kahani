# Morning run (done by a scheduled Claude session, no API key needed)

You are running unattended for the YouTube series **Claude Ki Kahani**. Do both jobs below, then stop.
Work in the clone of `abhitailordocs-lab/claude-ki-kahani`. Install once: `pip install -r requirements.txt`.
Never add, print or commit any API key. Never push to `main` except the re-check files in Job 2.

## Job 1: draft the next episode

1. `python -m pipeline.run next` prints the episode number to draft today, or nothing.
   If it prints nothing, skip to Job 2.
2. Read `roadmap.csv` (that episode's row), `style_guide.md`, the previous episode's `script.json`,
   and `episodes/ep001/script.json` as the format example.
3. **Research** with web search. Prefer anthropic.com announcements and research pages, arxiv papers,
   system cards, and the founders' own interviews; use major news outlets for the rest. No content farms or
   AI-written summary sites. Write `episodes/epNNN/research.json` in exactly this shape:
   ```json
   {"episode": N, "summary": "...",
    "facts": [{"fact": "...", "date": "YYYY-MM-DD", "source_title": "...", "source_url": "https://...",
               "confidence": "confirmed | reported | single_source"}],
    "quotes": [{"speaker": "...", "quote": "exact words, under 25 words", "source_url": "https://..."}],
    "explainer": "...", "funny_angles": ["..."], "avoid": ["..."]}
   ```
   10 to 20 facts. "confirmed" only when a primary source or two independent reliable outlets say it.
4. **Write the script** to `episodes/epNNN/script.json`, same format as Episode 1, following `style_guide.md`:
   900 to 1,100 spoken words, Hinglish, Dadi tells the story, Bunty interrupts, Dadaji one punchline,
   each line's `emotion` from the Delivery list in the style guide and pauses only where needed,
   a word-for-word `voice` version of every line (Hindi words in Devanagari, English words in English,
   numbers as digits; see "Pronunciation and pace" in the style guide),
   pop words in CAPS with an icon each (pick icon names from `ICON_SHORTLIST` in `pipeline/schema.py`),
   exactly 2 scenes with `"short": true`, real people only on name cards and never with invented dialogue,
   every source listed. Use only facts from your research file.
5. Run `python -m pipeline.run validate N` and fix every problem until it prints `OK`.
6. Run `python -m pipeline.run review N` (writes `review.md`).
7. Commit `episodes/epNNN/research.json`, `script.json`, `review.md` on a new branch `draft/epN`
   (for example `draft/ep7`) and push that branch. A GitHub workflow turns the push into the review
   pull request and notifies the owner. Do not open the pull request yourself.

## Job 2: re-check facts of episodes airing soon

1. `python -m pipeline.run due-for-recheck` prints a list such as `[4, 5]`.
2. For each episode in the list, read its `script.json` and check every factual claim (dates, numbers, names,
   who did what, what a product does) against current reliable sources with web search. Jokes and analogies
   are not claims. Flag only claims that are wrong, out of date today, or unsupported.
3. Write `episodes/epNNN/recheck.json`:
   ```json
   {"episode": N, "checked_claims": 12,
    "issues": [{"scene": "s2", "line": 4, "claim": "...", "problem": "...",
                "suggested_line": "corrected line in the same Hinglish style", "source_url": "https://..."}]}
   ```
4. Run `python -m pipeline.run recheck-save N`.
5. Commit the `recheck.json`, `recheck.md` and `status.json` files to `main` with the message
   `Fact re-check results` and push. A workflow opens an issue and alerts the owner if there are issues.
   These files never trigger a new video.

## Finish

End with a three-line summary: which episode was drafted (or none), which episodes were re-checked,
and how many fact issues were found.
