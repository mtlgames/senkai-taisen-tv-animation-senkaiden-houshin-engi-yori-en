# Font and text renderer

- **Verified** (glyphs rendered from the file): the font is in `SLPS_027.36`, 1bpp, 12x12, 24 bytes per glyph
  (12 big-endian u16 rows). Shift-JIS code to glyph address: `0x80034614`, one block per code range:
  `0x8140+` at `0x800AE688` (0xBD glyphs), `0x824F+` at `0x800AF888` (0xA3), `0x8340+` at `0x800B0908` (0x97),
  further blocks at `0x800B1808`, `0x800B2108`, `0x800B3308`, `0x800B4508`, `0x800B5708`, `0x800B6908`,
  `0x800B7B08`.
- Blitter `0x80034AD8` (and `0x80034E50`): packs a glyph into the 4bpp canvas at any pixel x (separate odd/even
  paths), y in pixel rows. A variable-width font therefore needs only the advance changed.
- String renderer `0x80034FC4`: column in `0x55C(gp)`, row in `0x560(gp)`, x = column x 12, wraps the canvas at
  23 columns. Characters typed into script text are drawn one at a time through `0x80040498`.
- ASCII table `0x800C3BC0`: maps `0x20..0x7E` to full-width codes.
