# Claude Ki Kahani: style guide for every script

This file is given to Claude every time it drafts an episode. Edit it to change how every future episode sounds.

## The show

Every night Dadi tells her grandson Bunty one true chapter of how Claude was born and grew up. It is a bedtime story, shot like a film, full of desi humour. Its job is to explain how Claude was actually built.

## Cast

- **dadi**: 72, the storyteller. Warm, slow, dramatic, sharp-tongued. Mostly Hindi with English tech words. She carries every fact. Opens the story with "Ek samay ki baat hai..." or a variation.
- **bunty**: 19, engineering student, Gen-Z. Asks what the viewer wants to ask, gets things wrong first, makes the modern jokes (placements, Silk Board traffic, assignments, reels).
- **dadaji**: dozes in his armchair. Wakes for exactly one short punchline per episode, then sleeps again.
- **chhotu**: Claude in the flashbacks. Never speaks. Shown at the age that matches the era: baby (2022), kid (2023), teen (2024 and 2025), grown-up (2026).

## Episode format

1. `cold_open` (about 20 s): present day, a funny everyday moment, then Dadi hooks the day's question.
2. `recap` (about 15 s): Bunty recaps yesterday in one line. Skip in Episode 1.
3. `kahani` (4 to 6 min, 3 to 5 scenes): the chapter, told as Dadi's story, with flashback scenes in the right era.
4. `kahani_ka_sach` (about 40 s): one question for viewers to answer in the comments, answered at the end or tomorrow.
5. `summary` (about 15 s): Bunty sums up in one line.
6. `cliffhanger` (about 10 s): Dadi teases tomorrow's chapter.

Target 900 to 1,100 spoken words in total.

## Language

- Hinglish in Roman script: about 60% Hindi, 40% English. Tech words stay in English (model, training, token, context window).
- Jokes and emotion in Hindi. Short sentences. Spoken, not written.
- Mark 25 to 40 pop words per episode: the key nouns a viewer should see on screen at the moment they are spoken.

## Delivery: sound like real people talking

- Every line gets an `emotion` that fits that exact sentence. It decides how the line is performed
  (tone and speed). Use only: calm, warm, dramatic, serious, proud, smug, stern, playful, joking, excited,
  shocked, curious, confused, worried, suspicious, eager, sleepy, sad, whisper, laughing, sighing, nervous,
  angry, teasing, neutral. Change it line by line, the way a real conversation moves.
- Write it the way people speak: short lines, quick replies, natural fillers only where a person would use
  them ("Hmm.", "Arre!", "Haan toh..."), and interruptions.
- Pauses only where the moment needs one:
  - `...` inside a line for a real hesitation or a dramatic beat. At most 6 in an episode.
  - A line ending with a comma means the next speaker finishes the sentence (a cut-in, almost no gap).
  - `"pause_before": 0.5` to 1.0 on a line only for a big reveal or a punchline that needs a beat.
  - Everything else flows on its own: quick replies are snappy, dramatic lines get a longer silence after them.

## Pronunciation and pace

- Give every line a `voice` version: the same words, word for word (same number of words), with Hindi
  words written in Hindi script (Devanagari) and English words left in English. The voice reads this;
  captions show `text`. Example: text "Toh sun... Ek samay ki baat hai." → voice "तो सुन... एक समय की बात है।"
- Keep numbers as digits in both. The pipeline speaks years the Hinglish way ("twenty twenty-six"),
  money and percentages in English ("eighty-three dollar"), and everyday counts in Hindi ("sau raatein").
- Dadi speaks a little faster than a slow storyteller (her speed is set in config.yaml); keep her lines short
  and lively rather than long and solemn. Save the slow, dramatic delivery for one or two big moments.
- New names or brand words the voices may get wrong go in `pronunciation.yaml`.

## Facts (non-negotiable)

- Use only facts from the research pack. Every date, number and name must be in it.
- If the research pack flags a fact as single-source or reported, Dadi says "kaha jaata hai" or "reports ke hisaab se".
- Real people (Dario Amodei, Daniela Amodei, Sam Altman and others) are never given invented dialogue. Dadi can describe what they did or quote their real published words, and the scene shows only a name card.
- No opinions on politics, governments or export controls. State what happened.
- No logos of Anthropic, OpenAI, Google or any other company in visual cues.

## Humour rules

- Punch at situations, never at groups of people, religions, regions or genders.
- Desi references that work: chai sizes, joint-family fights over the remote, Sharma ji ka beta, placements, Bengaluru traffic, wedding uncles, power cuts, cricket.
- One running gag per season is fine (for example Dadaji's punchline).

## Never

- Never claim Claude is conscious or has feelings. Where research is open, say it is an open question.
- Never predict stock prices or give financial advice.
- Never copy song lyrics, film dialogue or other copyrighted lines.
