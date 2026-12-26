# Script, text encoding, pointers

Addresses are for `SLPS_027.36` (load `0x80010000`, file offset = address - 0x8000F800, gp `0x800CEA50`).

## Encoding - verified

Plain Shift-JIS, inline in the script bytecode. Proof: the chunk holding 「ガラクタはヒドイなぁ。」 is in RAM byte for byte
(`0x800E96C8`) while that box is on screen, and read hooks hit the text from the drawing path.

The text mode byte reader (main loop `0x80040834`, draw `0x80040498`):
- `0x1B` leaves text for one opcode (the "escape" byte);
- a byte `< 0x80` or in `0xA0..0xDF` is a 1-byte character, anything else starts a 2-byte pair;
- ASCII `0x20..0x7E` is converted to a full-width Shift-JIS code through the table at `0x800C3BC0` (u16 per char),
  then drawn like any other glyph. So ASCII already draws, one 12 px cell each. **Verified by reading the code
  only**; a marker build must confirm it (phase 5).

## Script files - verified

`SCP/1..9/AV*.BIN`: sector 0 holds pairs of u32 (start sector, end sector), one pair per script chunk (404 chunks,
all beginning `40 00`); the gap after a chunk's end up to the next chunk holds that scene's `PRSTIM` image archive.
A chunk's script length is the big-endian u16 at chunk offset 2 (max `0x516A`; 14 bytes to about 1 KB of sector
slack, median 1 KB). The chunk is loaded at `0x800E96C8`.

`SCP/MAIN/S*.BIN` (no chunk table, script at offset 0): scenario test menu (`SED`, `S01`), data browser (`S07`),
quiz (`S08`), talk commands (`S09`), chapter titles (`S11`), name-entry character grid (`S12`), staff roll (`S14`).
`AMAP.BIN`: world-map text. These start with the same `40 00` form (**guess** for `AMAP.BIN`, not traced).

## VM and pointers

Opcode table `0x800C4E30` (0xB9 entries, zeros are unused). VM state: `+0x300` call stack pointer, `+0x304` pc,
`+0x568`/`+0x56A` text-mode flags; `0xC34(gp)` = chunk base. **Verified**: the opcode fetch at `0x800409C4`.

Argument reader `0x80035EEC(vm, n)`: a u16 type mask, then per argument (2 bits each): 0 = u8, 1 = u16,
2 = 4 bytes, 3 = u16 variable index (table `0x80102E70`). Results land at `vm+0x316`, 2 bytes each.

Jumps and calls are **u16 offsets from the chunk base** (opcode `0x28` = call: pc = base + arg 0; **verified** in the
handler). Handlers that load the base or write pc, so may take offsets (to be decoded one by one in phase 4):
`0A 0E 0F 1E 22 23 24 25 26 27 28 2A 43 68 69 6A 75 79 7C B0 B5 B6 B8`. Changing a string's length therefore
means relocating every such operand in its chunk.

## Control codes (`1B xx` inside text)

| Code | Handler | Meaning |
|---|---|---|
| `1B 00` | `0x800505F0` | end of text / return (**verified**: pops the call stack) |
| `1B 02 args` | `0x800508FC` | wait state 2 with a count (**guess**: timed pause) |
| `1B 03 args` | `0x80050940` | wait state 13 (**guess**) |
| `1B 04` | `0x80050984` | speaker-name text follows: cursor column reset, colour by speaker (**guess**) |
| `1B 06 args` | `0x8005071C` | set cursor column (0..22) and row (0..14) (**verified** in code) |
| `1B 07 args` | `0x800507B0` | set text colour (**guess**) |
| `1B 0D` | `0x800506AC` | by far the most common after text (**guess**: new line or wait for button) |

A dialogue line looks like `0F <mask> 01 00 <u16 id> <text> 1B 00`; the speaker block is
`0F <mask> 04 00 <u16> 1B 04 <name> 1B 00`.

## Text outside the script chunks

| Where | Strings (kana runs) | What |
|---|---|---|
| `SLPS_027.36` `0x846..0xBF98C` | 473 | system, battle and save messages (battle shouts, card errors) |
| `SCP/MAIN/*.BIN` | 599 | see above |
| `MINIHK/MINIKT/MINISP/MINIYZ` overlays | 35 | minigame messages |

Totals: about 317,000 Shift-JIS characters in script chunks, 11,300 distinct runs.

## Box sizes

Text canvas is 276 px wide (`0x800E0B40`, stride 138 bytes, 4bpp): 23 cells of 12 px. The dialogue box shows up to
3 lines (from screenshots). **Guess** until the phase-5 width gate measures every box.

## Free space (candidates only, trap-test before use)

- `SLPS_027.36` file `0xB7205..0xB8270`: 4,203 zero bytes (RAM `0x800C6A05..0x800C7A70`).
- The EXE is 0xC0000 bytes; growing it, and chunk growth past sector slack, are phase-5/7 questions.
