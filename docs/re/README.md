# Reverse-engineering notes

One file per subsystem. Mark every finding with how far it is proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely. Promote it to verified before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

Earlier work: none found (web searches in English and Japanese, 2026-12-26).

| File | Covers | State |
|---|---|---|
| [text.md](text.md) | encoding, script files, VM, pointers, control codes, text ranges, free space | encoding, files, instruction lengths and jump/text pointers verified; most escape meanings guessed |
| [font.md](font.md) | font in the EXE, blitter, cell grid, our proportional renderer | verified in game |
| [debug.md](debug.md) | script loader, text ops, save format, warp targets | verified by `tools/debug/regen.py` |
| [graphics.md](graphics.md), `graphics.tsv` | PRS archives, TIMs, graphics-text survey, movies | decompressor verified; no compressor yet |
