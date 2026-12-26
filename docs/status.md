# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate next (phases 0-5 done 2026-12-26). `build/senkai_en.cue` has the new renderer and no English
  text yet; it passes the smoke test.
- **Engine (phase 5):** proportional ASCII font (`asm/vwf.asm`, `docs/re/font.md`); `tools/insert.py` puts text of any
  length into scenario chunks, maps, menus and the program. The marker build shows ids in every box.
- **Boxes:** `tools/groups.py` has pixels, lines and bytes for each of the 38 text groups, `docs/boxes.tsv` the shots
  (in `work/qa/shots/boxes/`, not in git). `python -X utf8 tools/groups.py check` is the width gate.
- **Text:** `script/*.json`, 20,695 entries, 19,641 of them to translate, 5,960 distinct. Phase 5 found the 35 walkable
  maps (`script/MAIN/AMAP.json`), which phase 4 had taken for data.
- **Next, phase 6:**
  1. Fill `glossary.md` (names, places, items, skills; official English names first, decision D2) and the style rules
     that still hold template text; write `docs/translator-brief.md` and `docs/reviewer-brief.md` from the skill's assets.
  2. `python -X utf8 tools/batches.py split` gives each distinct text once, with speaker, group and limit; `merge` fills
     the copies. Line break `[nl]`, in program strings `[n]`. Dialogue may get more pages: `[01][04]`. Descriptions:
     `[n]` where a line ends (32 bytes a line for skills, 16 for items). Yes/no answers: two words, the build spaces them.
  3. Graphics text: 134 images in `docs/re/graphics.tsv`; needs a PRS compressor (none yet).
- **Phase 7 engine work:**
  - Save list: rows are read back from the Japanese card title; give the menu English place and hero names through its
    tables (`docs/re/text.md`, "Save titles").
  - Panel-game rules (`MINIYZ`, 4 strings): patch the overlay's renderer to 8 px a letter; until then they garble.
  - Name entry (`S12`): Latin grid; the default hero name and the password 藤崎竜 go with it.
  - "No items" panel: 12 px gap behind the first 36 px of the text (the original has it, too).
  - Place signs: text sits about 6 px left of the centre of its frame.
- **Limits to remember:** hero names in battle 11 bytes (60 px); place names 21 bytes (116 px); `S07` (CG browser) may
  not grow; a script body stays below 0x7000 bytes (`AV05_01.02` and `AV06_01.11` pass it at twice the Japanese
  length); staff roll `S14` has a fixed layout, one string per line.
- **Debug tool:** `docs/re/debug.md`. Rerun `tools/debug/regen.py --fresh` after engine, font or graphics changes, with
  `--rom build/senkai_en.cue` for the English build.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Question: some opening movies (`STR/B`) have Japanese burned in; showing
  English there means shipping re-encoded movie frames inside the patch (more game footage, bigger patch). Default
  if unanswered: decide at phase 6 from the measured size, preferring subtitles drawn at run time if workable.
