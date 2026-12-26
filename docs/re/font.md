# Font and text renderer

## The original - verified
- The font is in `SLPS_027.36`, 1bpp, 12x12, 24 bytes per glyph (12 big-endian u16 rows). Shift-JIS code to glyph
  address: `0x80034614`, one block per code range: `0x8140+` at `0x800AE688` (0xBD glyphs), `0x824F+` at `0x800AF888`
  (0xA3), `0x8340+` at `0x800B0908` (0x97), further blocks at `0x800B1808`, `0x800B2108`, `0x800B3308`, `0x800B4508`,
  `0x800B5708`, `0x800B6908`, `0x800B7B08`.
- Blitter `0x80034AD8` (and `0x80034E50`): packs a glyph into the 4bpp canvas at any pixel x, y in pixel rows.
- String renderer `0x80034FC4`; script text is typed one character at a time through `0x80040498`.
- ASCII table `0x800C3BC0`: maps `0x20..0x7E` to full-width codes.

## Ours: `asm/vwf.asm` - verified in game (marker, stress and wide builds)
- Replaces the routines at `0x80034E50..0x80035CD4`; it lives inside the space they took. ASCII is one byte per
  character with its own width (`fonts/widths.tsv`, 8x12 cells); Shift-JIS pairs keep the 12 px cell, so untranslated
  text looks as before. `tools/font.py` makes the binaries and measures English for the lint.
- Pen: `x = column * 12 + 0x560(gp) - 0x55C(gp)`. `0x55C(gp)` was the kerning after a comma and is a pixel count now;
  every routine that moves the cursor clears it.
- `text_end`: code `1B 00` clears the pen, except at the end of a name that code `1B 0A` put into a line
  (`0x56A(s0)` = 1), where the line goes on.
- Two ASCII letters are typed per tick, so English appears as fast as the Japanese did.
- Name box: windows 4..10 are its seven widths; opcode `95` picks one, which `insert.name_cells` sets from the English
  width. Their text area is widened to 10 columns and 128 px: names up to 110 px.
- Equipment stat labels: the two sprites of each label are moved together, 24 px in all.
- The double-size mode (`0xE20(gp)`, opcode `13`) is gone: no script uses it.
- Not covered: the minigame overlays (`MINIYZ` has its own renderer, `text.md`).
