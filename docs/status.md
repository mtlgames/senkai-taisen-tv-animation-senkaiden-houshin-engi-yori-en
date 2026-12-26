# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release done (all phases 0-9 passed, 2026-12-27). `release/Senkai_Taisen_Houshin_Engi_EN_v1.0.zip`
  (xdelta patch + player README, gitignored) is built, verified and **published** as GitHub release `v1.0` (D33).
  `tools/build.py` makes `build/senkai_en.cue`, the whole game in English.
- **Cleaned on 2026-12-27, after publishing:** the built images, `work/tree`, `work/qa/play` (what the phase 8 proof reads),
  and the emulator, armips and xdelta3 are deleted. Before more work: `tools/skill.py fetch_emu.py` for each (AGENTS.md, Paths),
  then `tools/build.py`; a new release needs a full QA round. `work/states` is deleted too:
  `tools/debug/regen.py --fresh --rom build/senkai_en.cue` makes the scene states again. The playtest sessions (`work/playtest`) are deleted, their findings are in `docs/bugs.md`.
- **Release:** `python -X utf8 tools/release.py --version 1.0 --force` (needs a current QA round of the build). Player
  README: `docs/release/README.md`. Screenshots: `docs/screenshots/`. Playtest findings and their rulings: `docs/bugs.md`;
  the playtesters did not reach the end of any chapter by playing (the warps and QA runs cover every scene).
- **Phase 8 proof:** `python -X utf8 tools/phase8.py`: smoke, every string on screen or excused (`docs/text_unshown.tsv`), no
  Japanese drawn, every redrawn picture on screen or excused (`docs/pictures_unshown.tsv`), centred boxes, a reviewer's "ok" on
  every sheet. It reads what the runs left in `work/qa`; how to make a full round (about 50 minutes) and the sheets:
  `docs/re/debug.md`, "QA runs". A changed build needs a new round; sheets with the same pixels keep their verdict.
- **Phase 7 proof:** `python -X utf8 tools/phase7.py` (build, tests, phase 6 proof, writes only where expected, polish
  list ticked). A new asm patch site goes into its `ASM` list.
- **After any text change** the chapters are stale: `tools/batches.py chapters`; `tools/skill.py qa_gate.py init
  work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`; `tools/review.py story` (only the changed ones, about 3
  minutes for all); `tools/review.py fixes REPORT..` and `tools/batches.py fix` until `tools/review.py verdicts` exits 0.
  Never write a verdict by hand. Findings decided against go into `docs/story-rulings.md`. `verdicts` adds Minors to
  `docs/polish.md`: phase 7 stopped applying them after three rounds (see the rulings); tick them after a later change.
- **Text:** `script/*.json`, 20,695 entries. Change lines through a file `id<TAB>English`: `tools/batches.py fix FILE` checks,
  wraps and copies the line to identical Japanese. Movie lines are in `docs/re/movies.tsv`. The build still moves a word
  down when one would stand alone on a last line, and centres answers (`groups.layout`): the screen may break a line one word
  earlier than `script/`.
- **Reviews:** `tools/review.py batch|story|verdicts|fixes` (codex, several at a time); pictures: `vqa.py` with
  `docs/visual-qa-brief.md` (this game's non-bugs are listed there).
- **Limits to remember:** hero names in battle 11 bytes (60 px); typed names 6 letters; place names 21 bytes (116 px);
  `S07` (CG browser) may not grow; a script body stays below 0x7000 bytes; the popup over a fighter 48 px.
- **Debug tool:** `docs/re/debug.md`. Rerun `tools/debug/regen.py --fresh` after engine, font or graphics changes, with
  `--rom build/senkai_en.cue` for the English build. Scene ids: first column of `tools/debug/scenes.tsv`; an unknown id
  gives a black screen, not an error.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Decided without an answer, open to change: D10 to D32 in `docs/decisions.md`
  (movie subtitles, what stays as art, names, icon pictograms, readings of staff names, terms, passwords, taller text
  sprites, version 1.0, "Jail Isle"). Someone who
  understands spoken Japanese could listen to the movies against `docs/re/movies.tsv`; the lines with a note first.
