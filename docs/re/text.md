# Script, text encoding, pointers

Addresses are for `SLPS_027.36` (load `0x80010000`, file offset = address - 0x8000F800, gp `0x800CEA50`).

## Encoding - verified

Plain Shift-JIS, inline in the script bytecode. Proof: the chunk holding 「ガラクタはヒドイなぁ。」 is in RAM byte for byte
(`0x800E96C8`) while that box is on screen, and read hooks hit the text from the drawing path.

The text mode byte reader (main loop `0x80040834`, draw `0x80040498`):
- `0x1B` leaves text for one opcode (the "escape" byte);
- a byte `< 0x80` or in `0xA0..0xDF` is a 1-byte character, anything else starts a 2-byte pair;
- ASCII `0x20..0x7E` is converted to a full-width Shift-JIS code through the table at `0x800C3BC0` (u16 per char),
  then drawn like any other glyph, one 12 px cell each. Our build draws ASCII with its own proportional font instead
  (`font.md`), so English is stored as plain ASCII.
- The game writes IBM-extension characters as `FAxx` (汜 = `FAF6`); Python's cp932 would pick the NEC copy
  (`tools/textfmt.py` maps them back).

## Script files - verified

`SCP/1..9/AV*.BIN`: sector 0 holds pairs of u32 (start sector, end sector), one pair per script chunk (404 chunks);
the gap after a chunk's end up to the next chunk holds that scene's `PRSTIM` image archive. A chunk is a 4-byte
header (`40 00`, then the big-endian u16 **body** length, header not counted) and the body. The chunk is loaded at
`0x800E96C8`; **every offset in an operand is from the body** (`0x800E96CC`), where execution starts.

`SCP/MAIN/S*.BIN` (no chunk table, chunk at offset 0): scenario test menu (`SED`, `S01`), data browser (`S07`),
quiz (`S08`), talk commands (`S09`), save messages (`S11`), name-entry character sets (`S12`), staff roll (`S14`).

`SCP/MAIN/AMAP.BIN` - verified: the 35 walkable maps. Sector 0 holds 101 u32 (map number -> first sector; the next
entry is its end). Each map is a script chunk (same 4-byte header) with help text, the save question, its menu, pause
lines and place records: stride 60, a 26-byte name padded with full-width spaces (418 names, 153 distinct). A place of
type 1 asks "…に入りますか？" on the button, type 3 enters at once (RAM table `0x800CFDD0`, stride `0x3e`, name at
+`0x24`). Its data tables hold offsets nobody mapped, so `insert.map_body` moves nothing: a longer text goes to the
end of the body and the instruction that shows it is repointed. Map 98 is the world map; its plaques are graphics.

## VM and pointers - verified

Opcode table `0x800C4E30`. Verified by `vm.disasm`: all 404 chunks decode to instructions, characters and one number
table, with no byte left over and no overlap (`tests/test_extract.py`).

- **Arguments** (reader `0x80035EEC`): a u16 type mask, then 2 bits per argument: 0 = u8, 1 = u16, 2 = 4 bytes,
  3 = u16 variable number (table `0x80102E70`). The count per opcode is `vm.ARGS`.
- **Variable length:** choices `2D 2E 2F 30 31` (argument 0 = entry count; an entry is a flag byte, then
  `u16 text, u16 target` when `flag & 0xC0 == 0`, 10 or 12 bytes otherwise), `97` (same, nothing when flagged),
  `2C` (count x 3 bytes), `22`/`23` (switch: `u16 value, u16 target` until target `FFFF`), `24` (random jump:
  `u8 weight, u16 target` until the weights reach 100).
- **Jump targets:** `28` call, `2A` goto, `75` random goto, `1C` if (else target, end target; `25 26 27 79` test a
  condition and jump to the stored one), `22 23 24` and choice entries.
- **Text pointers:** `0E`/`0F` argument 1, and choice entries. When it points right after the instruction the text
  is read in place and `1B 00` falls through; otherwise it is a call.
- Insertion (`tools/insert.py`, `tools/reloc.py`): scenario chunks and `S01 S07 S08 S09 S13` are rebuilt with every
  operand above relocated (also the jump table of `2C` and the number table of `7C`, `vm.TABLE`). `S11` appends longer
  strings and repoints its u16 table. `S14` and the test menu keep their layout, so their strings have a byte limit.
  A body may not pass `0x7000` bytes; `S07` is over that already and may not grow.
- **Other opcodes seen:** `68 05 00 <u16 kind> <u16 id>` calls another script (kind 1 = map number); `6D 03 00 28 00`
  starts the minigame in variable `0x28` (1 panel game against opponent variable `0x33`, 3 花狐貂 game, 0 and 2 the
  shooting games); `76 21 00 <u16 var> 00 <u32>` sets a variable; `95 <mask> <n>` sets the width of the name box in
  characters; `B8 55 00 <u16 table> <u16 index> <col> <row> <u8 centred>` draws a line of a u16 table (the yes/no
  answers). Choices end in a style argument: 1 = lines in the dialogue box (`choice`), others = plaques (`plaque`).

## Control codes (`1B xx` inside text)

| Code | Handler | Meaning | In script files |
|---|---|---|---|
| `1B 00` | `0x800505F0` | end of text / return (**verified**: pops the call stack) | ends every entry |
| `1B 01` | `0x800508A0` | wait for the button, next page (**guess**) | `[01]` |
| `1B 02 args` | `0x800508FC` | wait state 2 with a count (**guess**: timed pause) | `[02 ..]` |
| `1B 03 args` | `0x80050940` | wait state 13 (**guess**) | `[03 ..]` |
| `1B 04` | `0x80050984` | column reset, colour by speaker: opens name strings and new pages (**guess**) | `[04]` |
| `1B 06 args` | `0x8005071C` | set cursor column (0..22) and row (0..14) (**verified** in code) | `[06 ..]` |
| `1B 07 args` | `0x800507B0` | set text colour (**guess**) | `[07 ..]` |
| `1B 0A args` | `0x80050B4C` | insert a string built at body + `0x7000` (**verified** in game: `[0a 0100050000]` hero name, `[0a 0100000000]` item or reward); it runs as a call and ends with its own `1B 00` | `[0a ..]` |
| `1B 0D` | `0x800506AC` | new line (**guess**) | `[nl]` |

A dialogue line looks like `0F <mask> 01 00 <u16> <text> 1B 00`; the name box is
`0F <mask> 04 00 <u16> 1B 04 <name> 1B 00`.

## Text outside the script chunks - extracted, drawing path not traced

| Where | What | Script file |
|---|---|---|
| `SLPS_027.36` `0x800..0x8A00` | names and descriptions of skills, battle, quiz and save messages | `script/EXE.json` |
| `SLPS_027.36` `0x84200..0x86240` | character records (stride `0x40`, name first) | `script/EXE.json` |
| `SLPS_027.36` `0xBF2C0..0xBFA00` | short item and command names | `script/EXE.json` |
| `SCP/MAIN` `S11 S14` | NUL strings among u16 tables: save menu, staff roll | `script/MAIN/` |
| `SCP/MAIN/S12` | name-entry character sets (`namegrid`: not translated, rewritten by `insert.name_entry`) | `script/MAIN/S12.json` |
| `MINI*/MINI*.BIN` | minigame strings; almost all developer logs, `MINIYZ` has the panel-game rules | `script/OVL/` |

The panel-game rules have their own renderer (`0x80149FB0` in `MINIYZ`), sent to ours at `0x800BE000`
(`asm/miniyz.asm`, `tests/test_miniyz.py` runs it). The staff roll is rewritten as one stream at the end of `S14`
(`insert.staff_roll`).

## Name entry - verified on screen

One screen (code `0x800320C0..0x80033340`, again at `0x8004D300`) for the hero's name (`0xCFA(gp)` = 0: default,
forbidden names) and for the save shop's passwords. A cell is two bytes; the typed text is built at `0x800F1710`.
`S12` holds the pages (7 rows of 17 cells at `0xB12` and `0xC00`), the kanji list by reading and, from `0x25AC`, the
names the hero may not take, each ended by two NULs. In English: full-width Latin pages, digits in the one kanji
group kept, 6 letters for name and password, default "Sosho", the accepted name stored as ASCII
(`asm/nameentry.asm`). The five passwords (pointers at `0x800AD564`) are "Staff", "Amity", "Lotus", "Crest" and
"Meteor", full width in the program (`insert.PASSWORDS`): a player who knows the Japanese ones needs the README.

The two characters `\m` in battle and quiz strings (`[\m]`) wait for a button, then the text goes on (handlers
`0x80019898`, `0x8002E4E0`).

Log strings (only handed to `printf`, or written like a log) carry box `debug` and are not translated
(`textfmt.LOGS` names the ones the rules miss). u16 tables of character codes at `0xB43C0` and `0xB6F00` are not
strings.

## Save titles - verified by reading the code

The memory-card title is Shift-JIS, from the format at `0x684C`: chapter number, padded place name, padded hero name,
play time. The load menu reads the title back **by byte position**, so these parts stay Japanese (box `savekey`,
`textfmt.SAVE_KEYS`). What the menu shows comes from tables: `0x8003BE10` returns column 2 of the place table
`0x800C4A10` (12 bytes a row), hero names sit in `0x800C4CD8` (12 bytes a row) with special cases hard-coded at
`0x8003EC14..0x8003EC9C`; the row's format is `0x6908`. For English rows, fill column 2 with our own strings and
replace the special cases with a table lookup. Done in `asm/savelist.asm` with tables from `tools/savelist.py`.

## Script files (`tools/textfmt.py`)

`python -X utf8 tools/textfmt.py dump` writes `script/` (20,695 entries; keeps existing English). Ids are
`<file>.<chunk>.<offset in the body>` for chunks and maps, `<file>.<offset>` elsewhere. `box`: `say` (dialogue,
window 1), `name` (window 4), `choice`, `plaque`, `win0e_0` / `win0f_N` (other windows), `place`, `yesno`, `record`
(hero names, 11 bytes), `program`, `table`; not translated: `namegrid`, `debug`, `unused`, `savekey`.

## Box sizes

`tools/groups.py` sorts the 19,641 strings to translate into 38 groups by the box they are drawn in, with pixels, lines
and bytes (`BOX`); `docs/boxes.tsv` has the proof shot of each. Gate: `python -X utf8 tools/groups.py check`. The
canvas is 276 px wide (`0x800E0B40`, stride 138 bytes, 4bpp): 23 cells of 12 px.
- Descriptions in the program are cut by bytes, not at line breaks: skills every 32, items every 16. Write `[n]`; the
  inserter pads the lines (`groups.layout`). It also centres captions again and spaces yes/no answers.
- The panel-game rules (`MINIYZ.000318` and three more) go through a renderer of the overlay that draws one 12 px cell
  per byte **pair**: ASCII loses every second letter. Phase 7 patches it (`0x8013A92C`, `0x8013AAC0`, `0x80149FB0`,
  overlay base `0x80134480`) to step 8 px, 28 letters a line.

## Free space (candidates only, trap-test before use)

- `SLPS_027.36` file `0xB7205..0xB8270`: 4,203 zero bytes (RAM `0x800C6A05..0x800C7A70`).
- String pool of the English build (used by `tools/insert.py`): the glyphs of codes `9340..9872`, `0x800BEB08` up to
  `0x800C33D0`, 18,632 bytes. They are the rarest kanji, free once no Japanese is drawn.
- A scenario chunk grows by whole sectors into the filler at the end of the data track. The `0A` handler builds
  strings at body + `0x7000`, so a chunk may not grow past 28 KB (largest today: about 21 KB; at twice the Japanese
  length only `AV05_01.02` and `AV06_01.11` pass it).
