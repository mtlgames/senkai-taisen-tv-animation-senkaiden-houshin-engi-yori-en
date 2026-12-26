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
`ui` 69, `title` 20, `sign-in-background` 15, `sfx` 5, `poster` 4, `other` 21 (the file has 23 more rows since, see below). All 1,236 images were looked at, the
4-bit ones a second time by pixel index (phase 5): timscan draws the first palette only, and 00090 is nearly black in it.
Readings come from small art and some are partial: re-read the zoomed PNG before redrawing.

**A second look in phase 8** (codex, all 594 full pictures that were not listed) added 00205, the street outside the
medicine shop, redrawn; and 00124 (a 封 seal) and 00347/00355 (an emblem on a robe), kept. 00139 (jar and shop signs) and
00238 (banner, gate plaque) hold only strokes, like the ones of D15 below.

A picture that lies in several files may load at another place of video memory, with other transparency bits, in each:
the build writes pixels only (`gfx.put`). Copying the whole TIM broke the icons of the flying minigame.

**The special attacks** were missed by that survey and found on screen in phase 8: the 3D models in `HMD/HMD0.BIN` and
`HMD1.BIN` carry their own textures (Sony HMD "image primitives", uncompressed, format in `tools/hmd.py`), 1,180
different ones, all looked at (`tools/hmd.py` draws the sheets). Their ids are 2000 + the number `tools/hmd.py` gives.
15 with words are redrawn (`graphics/battle.py`): 斬, 動くな！, 五光石, 最大瞬間風速; seals, talismans and the 泡 on the
fish's sash stay (D11). No other file holds pictures: the rest of the disc is sound, movies and code.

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
- Left as they were, seen at 8x zoom to hold strokes but no character that can be read (D15): a banner far back in 00168
  (198,66); the small jars and the left sign in 00208; the gate and hill-temple plaques in 00334. Their rows in
  `graphics.tsv` say so, too; phase 8 looks at them on screen.

## Movies (STR) - burned-in Japanese

`STR/B/*` are 320x176 movies; `STR/T/*`, `STR/V/*` are 256x192 anime clips with no on-screen text seen (one frame
every 2 s). Text is burned into:
- `STR/B/01`: the opening captions (太古の中国 / 人間と仙人 / 紀元前11世紀 / 乱 …);
- `STR/B/09`: vertical captions (殷氏に知られる前に始末してやる！ …);
- `STR/B/10`: 完; `STR/B/15`: caption cards (自分を除いたみんなが、 … でしょ？);
- `STR/B/11`, `B/12`: place names on the scenery (崑崙 玉虚宮, 金鰲島).

Decision D10: subtitles drawn at run time in the empty bands above (burned-in text) and below (voice) the picture:
`asm/subs.asm` draws the cues `tools/subs.py` writes from `movies.tsv`, matched by movie table row (`0x800C40A4`,
32 bytes) and frame number, just before the frame is shown. `T` and `V` movies have a framed picture with a title band:
only the lower band is cleared and restored from the screen around it (D19).
`STR` files are 2336-byte sectors: `str2352.py` then ffmpeg reads them.

The cue sheet is `movies.tsv` (`tools/movies.py` checks it: every movie listed, times, 1 s and 18 letters a second, 2 lines
of 40, glossary): 38 of the 47 movies have a voice or a song, 16 texts are burned in. How the words were found: Whisper large-v3 without
voice detection, a second pass with the names as a hint, and anime-whisper as the other opinion; speakers from the frames
and the pronouns, wording from the script where a scene repeats it (B/01, B/15, B/13, B/08).

Second pass (2026-12-26, `tools/listen.py`): both recognisers and a voice detector again, on each cue by itself and on every
gap and clip ending in pieces of 4 s, then narrower windows and spectrograms where anything was heard. It found Taikobo's
cries after the explosion (B15-09) and the end of Dakki's song (B03-08); laughs, belches, screams and chuckles have no
subtitle. Every stretch of 1 s or more outside the voiced cues now has a `none` row that says what is heard there, and
`tools/movies.py` fails without one. Whisper's starts lie up to 0.6 s before the voice: 22 were moved to 0.1 s before it,
where the sound before the voice is quiet. The project has no human listener: what the recognisers disagreed on is marked in
the notes; the harness's reviewer corrected T22-01, V30-03 and V30-04 from the recording.
The Python environments: one with `faster-whisper` and its `nvidia-cublas/cudnn` wheels (`vad`, `lv3`), one with `torch` (CUDA)
and `transformers` (`anime`).

## Voices in the game (XA)

`XA_00` to `XA_19` hold 16 mono clips each: voices of lines that also stand in a text box, attack cries and battle quotes.
`XA_22` holds 5 stereo songs. A transcript of the clips was matched with the script: every sentence has its line there; what
matched nothing are cries, names called out (the hero's name in `XA_04`/`06`, 泡天魚 in `XA_17`) and misheard names. So the
voices outside the movies need no subtitles.

## Text drawn by the script font

The dialogue, the location card (西岐付近の小川) and menus built from strings are not graphics: see `text.md`.
