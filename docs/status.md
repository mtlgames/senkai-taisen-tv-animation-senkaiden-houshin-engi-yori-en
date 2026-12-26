# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build next (phases 0-2 done 2026-12-26). Last build: identity repack, no translation yet.
- **Debug tool (phase 2):** `python -X utf8 tools/debug/regen.py` (419 scripts from a cold boot, 2 edited saves, string
  viewer). Details in `docs/re/debug.md`. Rerun with `--fresh` after engine, font or graphics changes, with
  `--rom build/senkai_en.cue` for the English build (the base save is remade by deleting `work/saves/base.mcd`).
  Phase 3's check already exists: `python -X utf8 -m unittest tests.test_identity`.
- **Done:** tools, BIOS, guard hook; `tools/build.py` repacks both tracks byte-identical (`tests/test_identity.py`, which
  also covers phase 3's disc-level done-when). Recon in `docs/re/`: Shift-JIS script in `SCP/*/AV*.BIN` (404 chunks,
  VM opcode table `0x800C4E30`), 12x12 font in the EXE, `PRSTIM` image archives (`tools/prs.py`, `tools/timscan.py`),
  133 images with Japanese in `docs/re/graphics.tsv`, burned-in text in some `STR/B` movies.
- **Next:** phase 3 (identity check), then phase 4 extract. The save slot title (Shift-JIS in the card block,
  `docs/re/debug.md`) is text to translate too.
- **Later notes:** ASCII already maps to full-width glyphs (`0x800C3BC0`), so a marker build is cheap; English needs a
  VWF (the blitter takes any x). Phase 4 must decode the jump-taking opcodes listed in `docs/re/text.md`. Phase 6/7
  need a PRS compressor.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Question: some opening movies (`STR/B`) have Japanese burned in; showing
  English there means shipping re-encoded movie frames inside the patch (more game footage, bigger patch). Default
  if unanswered: decide at phase 6 from the measured size, preferring subtitles drawn at run time if workable.
