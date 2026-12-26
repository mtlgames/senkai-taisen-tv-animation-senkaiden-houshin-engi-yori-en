# Debug tool and save format

All of this is **verified** by `python -X utf8 tools/debug/regen.py` (419 scenes, the edited saves, the viewer)
unless marked.

## Script loads
`0x80041D24(a0)` loads and enters a script: `a0 = kind | id << 16`. The current one is at `0x800CF67C` (u16 kind,
u16 id). Kind 0 = `SCP/MAIN` script `id` (name table `0x800C5140`; 18 = SED), kind 1 = world/town map, kind
`BU*10 + NO` = chunk `id` of `SCP/BU/AVBU_NO.BIN`. `AMAP.BIN` (id 19) starts with a table: jumping into it crashes;
its maps are kind 1. Script opcodes `0x69` (go to another script) and `0x68` (call it) use this loader.

**Enter a map** the way the test menu does: set variables `0x10e`=1, `0x107`=0 (2 shows the help text), `0x100`=map,
`0x12c`=0, `0x101`=x, `0x102`=y, then `68 1,map`. For map 0 as `--inject` text (see below):
`7621000e010001000000 76210007010000000000 76210000010000000000 7621002c010000000000 762100010100a0000000
762100020100a0010000 68050001000000 170100ff7f`. A bare `SCENE='map_NN'` warp lacks those variables.

**Dead ends, on the original disc as well:** `av02_000`, `av02_001`, `av03_000`, `av09_000` stay black after a warp,
`main_09` freezes.

## Looking at boxes
- `tools/debug/tour.py SCENE.. --rom marker=build/senkai_marker.cue`: warp and take shots, on several builds side by
  side. `--keys "600 down;60 circle;60 -"` drives menus (one shot per step), `--poke "300 800E93C8 000102"` writes
  bytes that many frames after the warp (`@dd` = offset in the script), `--inject HEX` runs script instructions in
  place of the scene's next text. Offsets in the marker build differ from the Japanese ones: read them from
  `work/marker/`.
- `tools/debug/view.py`: any string, by `script/` id or typed (`"2=text in window 2"`), in the game's own box.
- `tools/debug/crops.py`: the same region of many shots on one sheet.
- `python -X utf8 tools/marker.py code 3f`: the string behind a two-character marker.
- Starting a minigame: `6D 03 00 28 00` with variable `0x28` set (`text.md`).

New Game ends by loading kind 10 id 0 (about frame 9840 with the presses in `tools/debug/warp.lua`); swapping that
load enters any script with a fresh game state. A chunk that needs story flags set by earlier chapters still opens,
but may take another branch (**guess**: not checked per chunk).

Useful scenes: `av12_015` battle preparation menu, `main_03`/`main_06` battle menus, `main_05` world map,
`main_07` CG browser, `main_08` quiz, `main_11` save/load, `main_12` password entry, `main_13` chapter select,
`main_14` staff roll, `main_18` test menu (title).

## Text ops
`0F <u16 mask> <args>`: arg 0 = 1 (line) or 4 (speaker name), arg 1 = text offset from the chunk base
(`u32 0x800CF684` = chunk load address `0x800E96C8` + 4). When the text follows the op it is read in place and
`1B 00` falls through to the next byte; otherwise it is a call. The VM fetches opcodes at `0x800409C4` (pc in v0).

## Save data
Card file `BISLPS-02736-SENKAI<slot>`, one block. Data at block offset `0x200`, `0x1800` bytes:

| Data offset | What |
|---|---|
| 0 | u32 checksum: sum of the other 1535 u32 words (load `0x8003E7E0`) |
| 4..0xFFF | script variables, u32 each (RAM `0x80102E70`, variable n at 4n) |
| 0x1000..0x14FF | a 0x500-byte block (contents not mapped) |
| 0x1500, 0x160A | two 0xFA-byte blocks (contents not mapped) |

Block offset 4 holds the slot title in Shift-JIS (chapter, play time, hero name). It stays Japanese, because the load
menu reads it back by position; what that menu shows is translated (`text.md`, "Save titles").
Which variable is the chapter, a level or an item is not mapped yet; map it by diffing two game-written saves when
the stress saves need it (phase 8).

## QA runs (phase 8)

`tools/debug/qa.py` plays the build by itself, `tools/debug/auto.lua` presses the buttons, takes a shot of every finished page
and logs what is drawn (`DRAW address bytes`, from `draw_char` `0x80034FC4` and `draw_string_at` `0x80035B48`), so "was this
line on the screen" is answered from the log, not from pictures. Order of a full round, about an hour with 9 emulators:

    qa.py play --seeds 1,2      every scene twice (another seed takes other answers)
    qa.py play av50_020 av50_008 av50_011 av51_005 av51_002 av52_001 av52_004 av62_019 av62_026 av70_044 --name en_name
          --var "POKE='1 80103000 57575757575700;1 80103078 57575757575700;200 80103000 57575757575700;200 80103078 57575757575700'"
    qa.py maps, movies, menus   place signs and doors; subtitles; the routes of menus.tsv
    pictures.py --show          jumps to every redrawn scene picture
    qa.py view                  what is still missing, in the game's own text box
    qa.py left --list, qa.py japanese, pictures.py, qa.py sheets

`menus.tsv` columns: name (`card1-7` = one route per number, `$N`/`$H` = the number, `$H` as two hex digits), scene, keys
(`<frames to wait> <button or ->`, `(..)x9` repeats), extras joined by ` | `, note. Extras: `POKE='<frame> <address> <bytes>;..'`
(every entry needs its own frame and address), `INJECT='<script bytes>'` written over the next text op, `SWAP=group,group`
shows every string of these groups in turn (through the pointer tables, because descriptions are copied before they are
drawn), `sav=FILE`.

Script facts found on the way:
- `44` plays a movie, `92` shows a character or picture, `8C` a background, `6C 0000 n` loads screen n, `6D 0300 2800` starts
  the minigame in variable `0x28` against opponent `0x33`, `6A [n, ..]` runs a built-in program: 15 = name on the Hoshin List,
  18 = chapter card (both read variable 50, `0x80102F38`), 26 = name or password screen, 33 = the picture before the title.
- `main_12` asks for the hero's name when variable 50 is 0, else for a password. The accepted name lies at `0x80103000` and
  `0x80103078`.
- Variable 51 (`0x80102F3C`) not 0 or 1: the CG browser opens its full menu.
- Entering a map needs its number in variable `0x100` and in the `68` instruction. Maps 21, 23, 25, 26 are isles to jump
  between, 98 is the world map.
- Screen 19 (a stone-throwing game, `EXE.00087c` to `0009a4`) and `main_01` (developers' test menu, reached only from the
  test menu `main_18`) cannot be reached by a player; they are not drawn, or stay Japanese.
- `av90_001`, a written prologue ("This is a tale of ancient China"), is a leftover: New Game plays the movie `STR/B/01` in its
  place and loads chapter 1, and a warp there shows a grey screen with the waiting cursor on the original disc as well.
- Fighter records: 64 bytes; behind the name at `0x80093A42` (Taikobo) HP, SP, then the skill slots at `0x80093A67`. The skill
  table has 32 bytes a skill, name pointer first, skill 10 at `0x80095B84`; attacks 0 to 219. An attack loads three
  models from `HMD0`/`HMD1` (`MODEL` lines of the log), other ones for the other side.
- Sprite layouts are data: lists at `0x800ADFF4`, each piece 32 bytes (kind, repeat, u, v, w, h, dx, dy, attributes, palette).
  The menu plaques were widened there (`asm/signs.asm`).
