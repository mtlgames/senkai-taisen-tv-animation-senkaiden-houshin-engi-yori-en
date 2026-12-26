# Translator brief - Senkai Taisen: TV Animation Senkaiden Houshin Engi yori (PS1, 2000)

You translate part of the Japanese script of an adventure/RPG on the 1999 TV anime of Hoshin Engi into English for a fan
patch. It is a fast, gag-heavy fantasy set in ancient China, with five heroes and real tragedy under the jokes.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents. Never edit anything but your own output files.
Read files over ~4 KB in parts (offset/limit, about 60 lines a time); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - voices and fixed wordings. Match them exactly.
2. The route file named in your dispatch (`docs/story/*.md`) - plot, who is who, reveals, voices, jokes with ideas. Don't
   give a reveal away early.
3. `build/terms_<batch>.txt` - binding glossary rows for this batch. The rulings and style rules are the first 25 lines
   of `glossary.md`; grep that file for any other name before inventing a spelling.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`, in file order (not always story order: chunk numbers are places).
- **The speaker column is a guess**: it repeats the last name plate. The hero of a route (route 5's always) speaks
  without a plate, so his lines carry somebody else's name, and "obtained" / "leveled up" lines are system text. Judge
  from the pronouns, the sentence endings and the neighbours.
- `say`, `window2` = dialogue; `choice` = the player's answer, one line, 264 px (about 45 letters); `caption`, `narration`
  = text on screen; `quiz` = question, answers, comment; `battle_quote` = a shout in battle.
- A text that occurs several times is listed once; other scenes use the same English.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII plus `♥ ★ ○ × △ □`; straight quotes, `...`, `--`.
- **Write dialogue as one running paragraph, no line breaks.** The tool breaks lines and adds pages, a page starting with a
  new sentence. A box holds 3 lines of about 45 letters: keep the English compact, one box where the Japanese has one, two
  at most for a long one. Same for quiz comments, but those have only one box of 3 lines.
- `[01][04]` ends a page: put it only where the Japanese has it, or where a pause makes the joke.
- Copy every other code where it belongs: `[02 ..]` and `[03 ..]` are pauses (keep them at the same point of the
  sentence), `[0a 0100050000]` prints the hero's name, `[0a 0100000000]` an item, `[06 ..]` `[07 ..]` place and colour the
  text and stay in front of it. No a/an before a name code, nothing glued on but `-chan`, `-kun`, `-han`, `'s`.
- In captions and narration keep the line breaks `[nl]` only if you want them there; the tool wraps those, too. In quiz and
  battle texts the break is `[n]`.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK. Try one line:
`python -X utf8 tools/batches.py fit --id <id> "text"`. If the check asks for a glossary term where the Japanese word means
something else, or the name would be silly to repeat, reword so the term is there; if that is impossible report it.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes). If the route file has an idea for a joke, use it or beat it.
- Natural spoken American English. Read every line as if an actor had to say it. No calques ("As expected of...", "It can't
  be helped", "That person", "I'll do my best"): find what an English speaker would say there.
- Keep the speaker audible: a line any speaker could have said is a mistake. But a voice is light seasoning, not a phonetic
  spelling of every word.
- Names and terms exactly as in the glossary, never abbreviated. If a line can't fit without losing meaning, keep the
  meaning and report it as `LONG: id`.
- Honorifics stay: -san, -sama, -kun, -chan, -dono, -han. Names in Western order.
- Readings in brackets, 妲己（だっき）, are dropped. A thought in （ ） keeps its brackets.
- Two choices of one menu must differ clearly and must not hint at the right answer more than the Japanese does.
- Sentence case. `...` instead of `……` and never at both ends of a line without need; `!!` and `!?` as in the Japanese, but
  not three in a row on every line.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
