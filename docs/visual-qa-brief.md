# Visual-QA reviewer brief - Senkai Taisen: TV Animation Senkaiden Houshin Engi yori (PS1)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- `glossary.md`, and for some menus the original's sheet beside the English one (`work/qa/sheets_jp/`, same ids).
- The sheets (`tools/debug/qa.py sheets`), by the first part of the id: `text` = crops of the dialogue box with the name
  plate, one picture a page; `scenes` = whole frames; `maps` = place signs and the questions at doors; `menus` = one
  route each (`tools/debug/menus.tsv` says what it does); `movies` = subtitles; `pictures` = redrawn graphics.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `sheets_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
The first part of an id says what the sheet shows: `text` = crops of the dialogue box with the name plate, one picture a
page; `scenes` = whole frames; `maps` = place signs and the questions at doors; `menus` = one route through menus or a
battle; `movies` = subtitles; `pictures` = redrawn graphics (whole screens, or the part of the screen around a word).

An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- this game's own:
  - the runs jump from scene to scene, so a frame may show a picture without its background, two scenes blending, black
    or white frames, a character of another scene, an empty box or name plate before its first letter, or a line cut off
    where the typing stands (a line without the lotus cursor at the bottom right is still typing);
  - a page may hold one short line ("...", "Dakki!!"): the original pauses there on purpose;
  - a small heart is a letter of the font, in any colour; honorifics (-san, -sama, -han, -chan) are kept on purpose;
  - the same frame drawn with its text box half open or closed, a dark box over a dark picture;
  - signs on maps zoom in and out, and a place near the edge of the map has part of its sign or question frame outside
    the screen, as in the original; labels of neighbouring isles may touch each other;
  - movies: Japanese burned into the picture stays, with the English in the band above it (captions) or below it (voices);
  - kept Japanese: the framed logo 仙界大戦 with its English line, the seal 封, emblems on clothes, script on talismans and
    seals, the 泡 on a fish's sash (`docs/re/graphics.tsv`, rows marked "kept");
  - "Item 25", "WS Paope 3", "Test ..." and the like are the original's unused entries; some lists are shown with every
    entry in turn, so the same name may stand in all rows, and a description may not belong to the name beside it;
  - in battles all three fighters may be Taikobo, with skills that are not theirs.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
