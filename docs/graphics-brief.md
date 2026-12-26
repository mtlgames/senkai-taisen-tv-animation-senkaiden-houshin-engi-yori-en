# Graphics brief - Senkai Taisen (PS1)

You redraw Japanese text drawn as graphics in English for a fan patch. Work only on the image ids named in your
dispatch. Do all the drawing yourself; do not dispatch subagents.

## Read first
1. Your rows in `docs/re/graphics.tsv` (`id`, Japanese, size, `en` = the wording to draw; notes in brackets or after the
   colon are for you, not text). The wording is fixed. If it cannot fit legibly, use the shortest wording you find
   acceptable and report it.
2. `tools/gfx.py`: the `Tim` class and the text helpers (docstrings), and `graphics/titles.py`, the finished pilot.
3. `glossary.md` for a name's spelling (grep it), `docs/story/*.md` for what a scene is about.
Read files over ~4 KB in parts (offset/limit); a whole read may come back cut.

## How
- A redraw is code: a `@redraw(ID)` function that changes `tim.px` in place, in the module `graphics/<module>.py` your
  dispatch names. It starts from the user's own disc, so never save or load original art as a file in the repo.
- 8-bit images: work in RGB (`tim.rgb()`), clean the Japanese away (`gfx.inpaint` over a mask of the letters, or a flat fill
  on a flat sign), lay the English over it (`gfx.text` / `gfx.line` / `gfx.fit` + `gfx.blend`), write it back with
  `tim.put_rgb` (nearest palette colour). Rotate or shear the coverage array to follow a sign's slant.
- 4-bit sheets: each piece uses one of up to 16 palettes, and the shown palette 0 may be wrong for it. Work with indices: look
  which indices the original letters use (fill, outline, shadow, ground), and draw with the same ones. `--pal N` shows
  another palette; find the one in which the piece looks right.
- Every piece on a sheet is cut out by the game at its original place: stay inside the original piece's rectangle and touch
  nothing else. Leave the art, frames, numbers and Latin text as they are.
- Transparent pixels (raw colour 0000) stay transparent where the original had none of its letters or outline.
- Match the original's colour, outline, glow, slant and weight. Fonts: only files in `fonts/` (`KaushanScript` = brush lettering,
  `CaveatBrush`, `PermanentMarker` = handwriting, `Bangers`, `LuckiestGuy`-like shouts, `BarlowCondensed` = narrow
  plain text, `Silkscreen`, `PixelifySans`, `Jersey10` = pixel labels; `gfx.pixel` for hard edges).
- Full words; make the type narrower (`stretch`) before you shorten.

## Check every image
`python -X utf8 tools/gfx.py render ID --zoom 3` writes `work/gfx/en/ID_cmp.png`: original left, English right. Read it and
look: every letter readable, spelled right, nothing left of the Japanese, no damage beside it. Iterate until you would
ship it. For small signs crop and enlarge (write your own crops to `work/gfx/s/`).

## You may write only
Your module `graphics/<module>.py` and files under `work/gfx/`. Don't edit `tools/`, `docs/`, `glossary.md` or another
module; don't run the build or an emulator; don't commit. If shared code lacks something, put the helper in your module.

## Report (your final message)
Ids done; ids not done or shortened and why; anything in the picture you read differently from the table.
