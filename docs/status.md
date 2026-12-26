# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check next (phases 0-6 done 2026-12-26). `build/senkai_en.cue` has the whole script and all
  redrawn graphics in English; it passes the smoke test, and a short tour shows English dialogue, menus and map names.
- **Phase 6 proof:** `python -X utf8 tools/phase6.py` (about 25 s): text lint, width gate, graphics, story verdicts. After a
  text change the chapters are stale: `tools/batches.py chapters`, review again the ones that changed (see Reviews).
- **Text:** `script/*.json`, 20,695 entries. Change lines through a file `id<TAB>English`: `tools/batches.py fix FILE` checks, wraps
  and copies the line to identical Japanese (to keep one copy different, put both ids in the file).
- **Reviews:** `tools/review.py batch|story|fixes` (codex, several at a time). Reports in `work/review/`, `work/qa/story/`.
- **Graphics:** `graphics/*.py` through `tools/gfx.py` (`docs/re/graphics.md`); 113 redrawn, 21 kept as art (D11).
- **Phase 7 engine work:**
  - Staff roll (`S14`): 77 lines are longer than their slot ("TOO LONG" in the build, so `tools/build.py` exits 1), but all
    of it (2,946 bytes) fits in the 3,150 of the Japanese: write the roll as one stream of strings in `tools/insert.py`.
  - Movie captions: draw subtitles at run time (D10), texts and times in `docs/re/movies.tsv`. Some movies have speech,
    not transcribed yet.
  - Save list: rows are read back from the Japanese card title; give the menu English place and hero names through its
    tables (`docs/re/text.md`, "Save titles").
  - Panel-game rules (`MINIYZ`, 4 strings): patch the overlay's renderer to 8 px a letter; until then they garble.
  - Name entry (`S12`): Latin grid; the default hero name and the password 藤崎竜 -> "Fujisaki" go with it.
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
- **Waiting on the user:** nothing blocking. Decided without an answer, open to change: D10 to D14 in `docs/decisions.md`
  (movie subtitles, what stays as art, names, icon pictograms, readings of staff names).
