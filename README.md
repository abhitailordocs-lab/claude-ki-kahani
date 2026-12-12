# Claude Ki Kahani: the automated pipeline

Dadi tells Bunty the true story of how Claude was built, one episode a night, 100 nights in a row.
This project makes those episodes almost entirely on its own.

## What happens every day

| When | What runs | Who |
| --- | --- | --- |
| 05:31 IST | A scheduled Claude task (on your Claude plan, no API credits) researches the next episode on the web and drafts the script in Dadi's style; see `tasks/morning_run.md` | automatic |
| 06:15 IST | A **pull request** appears on GitHub with the readable script, facts to double-check, new names to listen for, and sources. Your phone gets a message with the link | automatic |
| 06:15 IST | Approved episodes airing in the next 2 days get their facts re-checked on the web. If anything changed, a GitHub issue opens and your phone gets an urgent alert | automatic |
| Your time, ~20 min | Read it on your phone. Fix a joke or a fact in `script.json` if needed. **Merge** = approved | **you** |
| On merge | ElevenLabs voices every line with word timings (with pronunciation fixes), music and sound effects are mixed under the voices, Remotion animates the episode (lip-sync, pop-word icons, captions, era colour grades, camera moves), cuts 2 vertical Shorts, makes the thumbnail and uploads everything to YouTube scheduled for 19:00 IST on the episode's date | automatic |
| Any failure | Your phone gets an urgent alert with a link to the failed run | automatic |
| Optional, ~10 min | Watch the private, scheduled video in YouTube Studio before it goes live | you |
| Mondays 09:00 IST | YouTube Analytics pulled, Claude writes a short report in `reports/` | automatic |

## Files

```
config.yaml            channel, schedule, models, voice IDs
pronunciation.yaml     how the voices should say tricky names (Amodei, Claude, Nasdaq...)
assets/audio/          original music beds and sound effects (made by tools/make_sounds.py)
style_guide.md         how every script must sound (edit this to change the show)
roadmap.csv            all 100 episodes
episodes/epNNN/        research.json, script.json, review.md, status.json (build/ is not saved in git)
pipeline/              Python: research, write_script, review, voices, render, upload, analytics, run
video/                 Remotion template: Episode (16:9), Short (9:16), Thumbnail (1280x720)
.github/workflows/     daily-draft, produce, weekly-report
tools/get_youtube_token.py   one-time YouTube connection
tests/                 offline tests (no keys needed)
```

## One-time setup (about 1 hour)

1. **GitHub:** create a private repository and push this folder to it. In the repository go to
   Settings → Actions → General and tick **Allow GitHub Actions to create and approve pull requests**.
2. **Claude:** nothing to set up. Drafting and fact-checking run as a scheduled Claude task on your Claude plan.
   (Optional: to use the Claude API instead, add `ANTHROPIC_API_KEY` and re-enable the schedule in
   `.github/workflows/daily-draft.yml`.)
3. **ElevenLabs:** add your API key as `ELEVENLABS_API_KEY`. In the ElevenLabs Voice Library, pick (or design)
   three Indian voices: an older woman for Dadi, a young man for Bunty, an older man for Dadaji. Paste their
   voice IDs into `config.yaml` under `voices.cast`.
4. **YouTube:** follow the steps at the top of `tools/get_youtube_token.py`, run it once on your computer,
   and add `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` as secrets.
   YouTube keeps videos from an unaudited API project private. Until your project passes YouTube's API audit
   (request it in the Google Cloud console), open YouTube Studio and switch each video to Scheduled or Public.
5. **Phone alerts (pick one, both are free):**
   - Telegram: message @BotFather, create a bot, copy its token as `TELEGRAM_BOT_TOKEN`. Send your bot one message,
     then open `https://api.telegram.org/bot<token>/getUpdates` and copy `chat.id` as `TELEGRAM_CHAT_ID`.
   - ntfy: install the ntfy app, subscribe to a long random topic (for example `kahani-7f3k9x2q`) and add it as
     `NTFY_TOPIC`.
6. Create the playlist on YouTube and paste its ID into `config.yaml` (`channel.playlist_id`).
7. **Bank episodes before launch:** Actions → Daily draft → Run workflow, once per episode (1 to 10).
   Episode 1's script is already written: Actions → Produce episode → Run workflow → episode 1.

## Running it on your own computer

```bash
pip install -r requirements.txt
cd video && npm install && cd ..

python -m pipeline.run draft 2                        # research + script + review page
python -m pipeline.run validate 2                     # check the script format
python -m pipeline.run produce 2 --mock --no-upload   # test with silent stand-in voices (no credits)
python -m pipeline.run produce 2 --no-upload          # real voices and video, no upload
python -m pipeline.run produce 2                      # everything including the scheduled upload
python -m pipeline.run recheck 2                      # re-check an approved script's facts
python -m pipeline.run notify "test"                  # check your phone alerts work
python -m pipeline.run report                         # weekly report
python tools/make_sounds.py                           # remake the music and sound effects
cd video && npm run studio                            # preview and tweak the animation in the browser
python -m pytest -q tests                             # offline tests
```

## Music and sound effects

Every episode gets a music bed per scene (tanpura drone for Dadi's courtyard, a warm pad for flashbacks, a tabla
groove for montages, a low drone for secrets, playful plucks for Kahani ka Sach), rain in the courtyard, a whoosh
between scenes, a boom on year cards and a pop on every pop word. Music ducks under the voices automatically.

The sounds in `assets/audio/` are original and synthesised by `python tools/make_sounds.py`, so there is no licence
to worry about. For richer music, run `python tools/make_sounds.py --elevenlabs` once (uses ElevenLabs credits); the
mixer then prefers `assets/audio/generated/`. A script can pick a bed per scene with `"music"`, or leave it on `auto`.
Turn everything off with `video.music: false` in `config.yaml`.

## Pronunciation

Before voicing, words in `pronunciation.yaml` are swapped for spellings the voice says correctly; captions still
show the real spelling. Each review pull request lists names the voices have not said before. If one sounds wrong
in a finished video, add a line to `pronunciation.yaml`; every later episode uses it.

## When a fact changes after approval

The re-check opens a GitHub issue with the problem, a suggested corrected line and a source. Edit that episode's
`script.json` on GitHub and commit to main. The video is remade, the old scheduled upload is deleted and the new
one is scheduled in its place. Once an episode is live, fix it in YouTube Studio instead (pin a correction comment).

## Changing the look

- Characters are original SVG drawings in `video/src/Characters.tsx`. To use an illustrator's art, replace
  each component with `<Img>` layers (body, mouth-closed, mouth-open) and keep the same props.
- Sets are in `video/src/Backgrounds.tsx`, era colour grades in `ERA_GRADE`.
- Pop-word icons come from Lucide (ISC licence). The script picks icon names; `python -m pipeline.run validate`
  checks they exist.

## Rules the pipeline keeps for you

- Real people get only a name card. No AI faces, AI voices or invented lines for them.
- Every script lists its sources, which go into the YouTube description.
- Facts that the research marks as reported or single-source are flagged in the pull request.
- Every upload is marked as containing synthetic media (AI voices).
- Your two checkpoints (merge, and the optional final watch) are the human input YouTube expects from monetized channels.

## Running costs to check before you choose plans

Claude API (research with web search and two script passes per episode), ElevenLabs characters for about
100 × 5 to 7 minutes of speech, and GitHub Actions minutes (a render takes roughly 20 to 40 minutes; private
repositories include a monthly free allowance).
