# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check next (phases 0-6 done 2026-12-26). `build/senkai_en.cue` has the whole script and all
  redrawn graphics in English; it passes the smoke test, and a short tour shows English dialogue, menus and map names.
- **Phase 6 proof:** `python -X utf8 tools/phase6.py` (about 25 s): text lint, width gate, graphics, movie cue sheet, speakers,
  story reviews. The harness's review of phase 6 found the first story verdicts worthless (written by a script, no speakers in the
  chapters); redone 2026-12-26 with speakers, branches and movies: every chapter was reviewed again after its last change.
  Its second review (r2) found missing speech in the movies: fixed by a second listening pass (`tools/listen.py`).
- **After any text change** the chapters are stale: `tools/batches.py chapters`; `tools/skill.py qa_gate.py init
  work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`; `tools/review.py story` (only the changed ones, about 3
  minutes for all); `tools/review.py fixes REPORT..` and `tools/batches.py fix` until `tools/review.py verdicts` exits 0.
  Never write a verdict by hand. Findings decided against go into `docs/story-rulings.md`.
- **Text:** `script/*.json`, 20,695 entries. Change lines through a file `id<TAB>English`: `tools/batches.py fix FILE` checks, wraps
  and copies the line to identical Japanese (to keep one copy different, put both ids in the file).
- **Reviews:** `tools/review.py batch|story|verdicts|fixes` (codex, several at a time). Reports in `work/review/`,
  `work/qa/story/reports/` (first line: SHA-1 of the chapter that was read). `docs/polish.md`: 98 open
  Minors, each with its finished line, to apply in one go in phase 7 (then review the changed chapters again).
- **Graphics:** `graphics/*.py` through `tools/gfx.py` (`docs/re/graphics.md`); 113 redrawn, 21 kept as art (D11).
- **Phase 7 engine work:**
  - Staff roll (`S14`): 77 lines are longer than their slot ("TOO LONG" in the build, so `tools/build.py` exits 1), but all
    of it (2,946 bytes) fits in the 3,150 of the Japanese: write the roll as one stream of strings in `tools/insert.py`.
  - Movie subtitles: draw them at run time (D10, D17) from `docs/re/movies.tsv`: 144 voiced cues in 38 movies, 16 burned-in
    texts (rows of the kinds `none` and `silent` are not drawn: they record what is heard where nobody speaks); at most 2 lines of 40 letters. `STR/T` and `STR/V` are 256x192: check how much band is left there. The words come from
    speech recognition (`docs/re/graphics.md`), unclear ones have a note.
  - Save list: rows are read back from the Japanese card title; give the menu English place and hero names through its
    tables (`docs/re/text.md`, "Save titles").
  - Panel-game rules (`MINIYZ`, 4 strings): patch the overlay's renderer to 8 px a letter; until then they garble.
  - Name entry (`S12`): Latin grid; the default hero name and the password 藤崎竜 -> "Fujisaki" go with it. The button "Init"
    (`EXE.0bf764`, 24 px) should read "Reset" (27 px): widen the column (D18) after checking what the button does.
  - "No items" panel: 12 px gap behind the first 36 px of the text (the original has it, too).
  - Place signs: text sits about 6 px left of the centre of its frame.
  - Topic list (the small yellow list under Talk): "Gatekeeper" touches the frame, seen in `av50_001`.
- **To look at on screen (phase 7 or 8):** the byte code `[\m]` in `EXE.00558c` and `EXE.00092c` (effect unknown);
  the pictures listed at the end of the survey in `docs/re/graphics.md`.
- **Limits to remember:** hero names in battle 11 bytes (60 px); place names 21 bytes (116 px); `S07` (CG browser) may
  not grow; a script body stays below 0x7000 bytes.
- **Debug tool:** `docs/re/debug.md`. Rerun `tools/debug/regen.py --fresh` after engine, font or graphics changes, with
  `--rom build/senkai_en.cue` for the English build. Scene ids: first column of `tools/debug/scenes.tsv`; an unknown id
  gives a black screen, not an error.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Decided without an answer, open to change: D10 to D18 in `docs/decisions.md`
  (movie subtitles, what stays as art, names, icon pictograms, readings of staff names, terms). Someone who understands spoken
  Japanese could listen to the movies against `docs/re/movies.tsv`; the lines with a note first.
