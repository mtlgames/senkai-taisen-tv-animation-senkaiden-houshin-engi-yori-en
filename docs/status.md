# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool not started (phases 0 and 1 done 2026-12-26). Last build: identity repack, no translation yet.
- **Done:** tools, BIOS, guard hook; `tools/build.py` repacks both tracks byte-identical (`tests/test_identity.py`, which
  also covers phase 3's disc-level done-when). Recon in `docs/re/`: Shift-JIS script in `SCP/*/AV*.BIN` (404 chunks,
  VM opcode table `0x800C4E30`), 12x12 font in the EXE, `PRSTIM` image archives (`tools/prs.py`, `tools/timscan.py`),
  133 images with Japanese in `docs/re/graphics.tsv`, burned-in text in some `STR/B` movies.
- **Next:** phase 2 debug tool per the skill: warp to any scene (start from the scenario test menu scripts
  `SCP/MAIN/SED.BIN` / `S01.BIN` and the movie-test lines in AV chunks: the game has a leftover test menu), then
  `tools/debug/scenes.tsv` + states. Reaching the first dialogue from cold boot: `tools/routes/boot.txt`, then circle
  every 240 frames (about 25 presses to the chapter 1 card, a few more to the first box).
- **Later notes:** ASCII already maps to full-width glyphs (`0x800C3BC0`), so a marker build is cheap; English needs a
  VWF (the blitter takes any x). Phase 4 must decode the jump-taking opcodes listed in `docs/re/text.md`. Phase 6/7
  need a PRS compressor.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Question: some opening movies (`STR/B`) have Japanese burned in; showing
  English there means shipping re-encoded movie frames inside the patch (more game footage, bigger patch). Default
  if unanswered: decide at phase 6 from the measured size, preferring subtitles drawn at run time if workable.
