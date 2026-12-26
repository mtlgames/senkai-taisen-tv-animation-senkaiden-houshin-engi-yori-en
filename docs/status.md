# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build next (phases 0-4 done 2026-12-26). Last build: identity repack, no
  translation yet; boots to the title screen.
- **Text (phase 4):** `script/*.json`, 19,524 entries (`python -X utf8 tools/textfmt.py dump`, format in its header).
  `tools/vm.py` disassembles every script chunk with no byte left over; `docs/re/text.md` has the opcodes and pointers.
- **Debug tool (phase 2):** `python -X utf8 tools/debug/regen.py` (419 scripts from a cold boot, 2 edited saves, string
  viewer). Details in `docs/re/debug.md`. Rerun with `--fresh` after engine, font or graphics changes, with
  `--rom build/senkai_en.cue` for the English build (the base save is remade by deleting `work/saves/base.mcd`). The
  viewer takes `av10_003:<hex offset from chunk start>` ids, not the `script/` ids (those are offsets in the body,
  chunk start + 4): teach it the latter when phase 5 needs it.
- **Done:** tools, BIOS, guard hook; `tools/build.py` repacks both tracks byte-identical to the dump
  (`tests/test_identity.py`); recon in `docs/re/`: 12x12 font in the EXE, `PRSTIM` image archives (`tools/prs.py`,
  `tools/timscan.py`), 133 images with Japanese in `docs/re/graphics.tsv`, burned-in text in some `STR/B` movies.
- **Next:** phase 5: VWF decision and engine spike, marker build (insert `script/` back into the disc), box widths per
  `box` value, copy the skill's `batches.py` into `tools/` and fit its adapter (skip boxes `debug` and `namegrid`,
  tokens are `[..]`, line break `[nl]`, `[n]` in program strings).
- **Later notes:** ASCII already maps to full-width glyphs (`0x800C3BC0`), so a marker build is cheap; English needs a
  VWF (the blitter takes any x). Inserting longer text: relocate the operands listed in `docs/re/text.md`, or append
  the text to the chunk and repoint the `0E`/`0F` argument (mind the inline case). `S12` needs a Latin name-entry
  grid. Phase 6/7 need a PRS compressor.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Question: some opening movies (`STR/B`) have Japanese burned in; showing
  English there means shipping re-encoded movie frames inside the patch (more game footage, bigger patch). Default
  if unanswered: decide at phase 6 from the measured size, preferring subtitles drawn at run time if workable.
