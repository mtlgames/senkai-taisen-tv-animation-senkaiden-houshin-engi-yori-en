# Graphics and the graphics-text survey

## Containers - verified

- Plain TIM files (`TIM/*.TIM`, `MINI*/TIM/*.TIM`) and `PRSTIM` archives of compressed TIMs (in `TIM/*.BIN`,
  `MINI*/TIM/*.BIN`, `AMAP/*.PRS`, and after each script chunk inside `SCP/*/AV*.BIN`).
- Format and decompressor: `tools/prs.py` (read from `0x800602B4`; 8,333 TIMs decode, checked by
  `tests/test_recon.py` and by eye). `prs.compress` packs 1-2 % smaller than the original. A match may not overlap the
  output position: the game's decompressor does not repeat a run the way most LZ ones do.
- Redraws: one function per image in `graphics/*.py` (code only, no original art), drawn on the disc's own picture by
  `tools/gfx.py`; the build swaps each archive by content and keeps its size. When an archive gets too big, its untouched
  pictures are packed again, too. Look: `python -X utf8 tools/gfx.py render 348` -> `work/gfx/en/00348_cmp.png`. Check
  (13 s): `tools/gfx.py check`. Two archives are nearly full: `AV03_00.BIN` 0x19e000 and `AV03_03.BIN` 0xea800.
- Extract everything: `python -X utf8 tools/timscan.py work/gfx/tim` (PNGs, contact sheets, `index.tsv`;
  about 75 s; 1,236 distinct images). Ids are stable as long as the scan order is.

## Survey: every image with Japanese - `graphics.tsv`

134 distinct images (`id` is timscan's; `copies` counts identical placements: patch them all). Kinds:
`ui` 69, `title` 20, `sign-in-background` 15, `sfx` 5, `poster` 4, `other` 21. All 1,236 images were looked at, the
4-bit ones a second time by pixel index (phase 5): timscan draws the first palette only, and 00090 is nearly black in it.
Readings come from small art and some are partial: re-read the zoomed PNG before redrawing.

The main groups:
- `TIM/S04.BIN`: chapter title cards (第一章 … 最終章) and names; `TIM/S13.BIN` the chapter list.
- `TIM/S05.BIN`: enemy name plates.
- `TIM/S03.BIN`, `S06.BIN`: battle and preparation menus.
- `TIM/AMAP/AM.BIN`: world-map place names.
- `MINI*/TIM`: minigame banners and buttons.
- Title screens: `SCP/9/AV09_00.BIN`, `MINISP/TIM/SPEV1.BIN`.

Decisions D5 and D11: 113 rows are redrawn, 21 kept as art (costume emblems, seals, wing marks); the column `en` has the
English or `kept: <reason>`. The framed logo stays on 50, 597 and 1084.

To look at on screen in phase 8 (seen only on the sheets so far):
- 00040: the big "Perfect!" is a two-colour checker, because no single colour shows in all eight palettes.
- 00015/64/69: "Max HP" is dim in palette 5, as the Japanese was.
- 00437/439/441: the name tag "Ryogaku" runs to the bottom edge; a text box may cover it.
- Left as they were, too faint to read: a banner far back in 00168, jar labels in 00208, hillside plaques in 00334.

## Movies (STR) - burned-in Japanese

`STR/B/*` are 320x176 movies; `STR/T/*`, `STR/V/*` are 256x192 anime clips with no on-screen text seen (one frame
every 2 s). Text is burned into:
- `STR/B/01`: the opening captions (太古の中国 / 人間と仙人 / 紀元前11世紀 / 乱 …);
- `STR/B/09`: vertical captions (殷氏に知られる前に始末してやる！ …);
- `STR/B/10`: 完; `STR/B/15`: caption cards (自分を除いたみんなが、 … でしょ？);
- `STR/B/11`, `B/12`: place names on the scenery (崑崙 玉虚宮, 金鰲島).

Every caption with its times and English: `movies.tsv`. Decision D10: subtitles drawn at run time in the empty bands above
and below the picture (phase 7). Some movies have speech, too; it is not transcribed yet. `STR` files are 2336-byte sectors: `str2352.py` then ffmpeg reads them.

## Text drawn by the script font

The dialogue, the location card (西岐付近の小川) and menus built from strings are not graphics: see `text.md`.
