# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator next (phases 0-7 done; 7 on 2026-12-27). `build/senkai_en.cue` has the whole script,
  the redrawn graphics, movie subtitles and the engine work in English; it passes the smoke test.
- **Phase 7 proof:** `python -X utf8 tools/phase7.py` (build, tests, phase 6 proof, writes only where expected, polish
  list ticked). A new asm patch site goes into its `ASM` list.
- **After any text change** the chapters are stale: `tools/batches.py chapters`; `tools/skill.py qa_gate.py init
  work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`; `tools/review.py story` (only the changed ones, about 3
  minutes for all); `tools/review.py fixes REPORT..` and `tools/batches.py fix` until `tools/review.py verdicts` exits 0.
  Never write a verdict by hand. Findings decided against go into `docs/story-rulings.md`. `verdicts` adds Minors to
  `docs/polish.md`: phase 7 stopped applying them after three rounds (see the rulings); tick them after a later change.
- **Text:** `script/*.json`, 20,695 entries. Change lines through a file `id<TAB>English`: `tools/batches.py fix FILE` checks,
  wraps and copies the line to identical Japanese. Movie lines are in `docs/re/movies.tsv`.
- **Reviews:** `tools/review.py batch|story|verdicts|fixes` (codex, several at a time).
- **For phase 8 to look at** (not seen on screen yet, or cosmetic):
  - "No items" panel: 12 px gap behind the first 36 px of the text (the original has it, too).
  - Place signs: text sits about 6 px left of the centre of its frame.
  - Topic list (the small yellow list under Talk): "Gatekeeper" touches the frame, seen in `av50_001`.
  - The byte code `[\m]` in `EXE.00558c` and `EXE.00092c` (effect unknown); the pictures listed at the end of the survey in
    `docs/re/graphics.md`.
  - Panel-game rules: tested by running the renderer (`tests/test_miniyz.py`), not seen in the game (needs a won round).
  - Save list rows with a place name, and subtitles of the movies beyond B/01 and T/22.
  - Name entry: the name screen was reached by patching `main_12`; the forbidden names and a password that unlocks an item
    were checked by tests only.
  - `main_01` is a developer scenario test menu, still Japanese: find out whether a player can reach it.
- **For phase 9:** the README lists the five English passwords (D20).
- **Limits to remember:** hero names in battle 11 bytes (60 px); typed names 6 letters; place names 21 bytes (116 px);
  `S07` (CG browser) may not grow; a script body stays below 0x7000 bytes.
- **Debug tool:** `docs/re/debug.md`. Rerun `tools/debug/regen.py --fresh` after engine, font or graphics changes, with
  `--rom build/senkai_en.cue` for the English build. Scene ids: first column of `tools/debug/scenes.tsv`; an unknown id
  gives a black screen, not an error.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Decided without an answer, open to change: D10 to D20 in `docs/decisions.md`
  (movie subtitles, what stays as art, names, icon pictograms, readings of staff names, terms, passwords). Someone who
  understands spoken Japanese could listen to the movies against `docs/re/movies.tsv`; the lines with a note first.
