# Graphics and the graphics-text survey

## Containers - verified

- Plain TIM files (`TIM/*.TIM`, `MINI*/TIM/*.TIM`) and `PRSTIM` archives of compressed TIMs (in `TIM/*.BIN`,
  `MINI*/TIM/*.BIN`, `AMAP/*.PRS`, and after each script chunk inside `SCP/*/AV*.BIN`).
- Format and decompressor: `tools/prs.py` (read from `0x800602B4`; 8,333 TIMs decode, checked by
  `tests/test_recon.py` and by eye). **No compressor yet**: re-inserting a redraw needs one (phase 6/7).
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

Default (decision D5): translate all of it. `other` rows that are costume emblems or one-character marks
(collar patches, 雷/風 wing marks) are art, not text to read: mark them kept when redrawing is decided.

## Movies (STR) - burned-in Japanese

`STR/B/*` are 320x176 movies; `STR/T/*`, `STR/V/*` are 256x192 anime clips with no on-screen text seen (one frame
every 2 s). Text is burned into:
- `STR/B/01`: the opening captions (太古の中国 / 人間と仙人 / 紀元前11世紀 / 乱 …);
- `STR/B/09`: vertical captions (殷氏に知られる前に始末してやる！ …);
- `STR/B/10`: 完; `STR/B/15`: caption cards (自分を除いたみんなが、 … でしょ？);
- `STR/B/11`, `B/12`: place names on the scenery (崑崙 玉虚宮, 金鰲島).

Redrawing or subtitling these, and whether the movies and `XA/` audio have speech to subtitle, is open
(`docs/status.md`). `STR` files are 2336-byte sectors: `str2352.py` then ffmpeg reads them.

## Text drawn by the script font

The dialogue, the location card (西岐付近の小川) and menus built from strings are not graphics: see `text.md`.
