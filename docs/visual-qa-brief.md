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
  - in battles all three fighters may be Taikobo, with skills that are not theirs;
  - `text/view_*` pages are drawn one by one by a viewer, outside the story: the name plate is often the one of an earlier
    line or empty, menu buttons ("Talk", "Move") may stand over it, and a lone page may be blank. Judge only the text in
    the box there;
  - a hero may be called "WWWWWW" (the widest name a player can type), "Sosho" or "Hero" on the plate; a picture shown by
    a test may have an empty name plate over part of it, and its words may be cropped at the tile's edge;
  - `text/av20_*`: a black block with white specks behind the plate on a white backdrop, the same on the original disc;
  - a sentence may run over two pages or two subtitles where the original breaks it, too (mostly at a comma), and dots
    that come one group after the other ("Bunchu... ... ...") are timed pauses;
  - an empty quiz box is caught between the question and its answers;
  - the Hoshin List scroll lies on its side, as in the original; "No items" stands at the upper left of its list;
  - the purple cursor on a map stands on the sign it has chosen; "Training Isle" is the isle, "Training Site" a place on it;
    the sign "Castle: Area 2" does not exist in the game;
  - battle menus slide in from the left edge; "Peak gust: 120 m/s _" has a blinking cursor; the frame's rows are thinned out
    by the 3D engine; the word on the blue ball is split as "Goko-seki" to fit a round face, YUME-KOJI fills two bubbles;
  - lists and equipment menus shown as a crop (`menus/battle_items`, `text/av24`, `text/av30`): a row cut by the edge of the
    tile is cut by the crop, not by the game; `\m`, `%d`, `%s` and a split word on a `text/view_*` page are codes that only
    the battle or quiz window understands (seen filled in on `menus/*`);
  - a name stands at the left of its plate, and the hero's plate has a fixed width for the longest name; the title menu and
    the hidden "Movie Test" page are aligned to the left edge the original gives them;
  - the contest poster on the wall is scribbled over ("Lovely", "LOVE", "The best!") across its title and date, as in the
    original; a clean copy of it is on another picture;
  - "C. Komei" is Chokomei's pen name (Ｃ．公明); Hotengyo's "Boss" is あんさん, his "Master" is another word;
  - `text/av20_*`: a visit to one shop may have an empty plate after a choice, and both shops there use the plate "Bun
    Seller", as in the original script;
  - `text/view_224` and `view_225`: the written prologue ("This is a tale of ancient China", scene `av90_001`) is a leftover
    that a player never sees: the movie took its place, and the original disc shows a grey screen without text there. The
    viewer draws these lines at the plate, cut off;
  - the space between "!!" or a heart and the next word is 3 pixels wide: zoom in before calling it missing;
  - "Yo Zen" is Yozen's alias in the contest, "look-alike contest" a looser word than the "body double contest" there;
    quiz examples may hold all answers in one line, "Hakutsuru" alone is how his friends call Hakutsuru Doji;
  - white text over a flash of light, and small vertical signs on the painted world map, are as readable as the original's;
  - animated plaques open and close (a word squeezed to a few rows of pixels is one frame of that);
  - the shop picture's jars, Sengyoku's manga page ("TODAY!") and a robot's plate over the letters "Coma" are as drawn;
  - faded seal script on walls, spheres and floating stones, emblems and lettering on clothes, scribbles on far shop signs,
    banners and jars that form no readable character: kept as art.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
