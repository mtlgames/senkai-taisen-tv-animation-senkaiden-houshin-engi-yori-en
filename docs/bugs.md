# Bugs from the agent playtest of the release candidate (2026-12-27)

Seven playtesters, one or two chapters each (`docs/playtester-brief.md`; sessions in `work/playtest/`). Every line is
fixed or waived; `tools/release.py` refuses an open one.

- [x] (fixed) text - place signs, "Enter ...?": the bottom of g, j, y cut off ("Shoppinq") - the program's sprite layouts showed 12 rows of a line; now 13 (`tools/textheight.py`)
- [x] (fixed) text - battle command menu: "Hotengyo" read "Hotenquo" - the same cause
- [x] (fixed) wording - battle preparation: "Enemy Skills" opens the enemy's numbers - redrawn as "Enemy Stats"
- [x] (fixed) wording - equipment screen: "Nothing on" - "None"
- [x] (fixed) wording - map sign "Record Keeper" made the prompt read as entering a person - "Record Keeper's"
- [x] (fixed) wording - "She feeds on Yin" (AV01_00.00.0cd9) - "She is bleeding Yin dry"
- [x] (fixed) wording - "living off the fat of the land" (AV01_00.00.1961)
- [x] (fixed) wording - "a sight for sore eyes" (AV04_06.06.07b7) - "quite a show"
- [x] (fixed) wording - "the Buseio, Hiko / Ko" broken over two lines (AV04_00.00.05bb)
- [x] (fixed) text - prison isle map: "Prison Isle 4" ran into "Prison Isle 2" (found by the sheet review) - "Jail Isle" (D32)
- [x] waived: "he's a big man" (AV04_00.07.0632) reads as physical size - it is a running joke of the script; the story review wants it kept
- [x] waived: stat rows all read "Elm" - the one abbreviation of D12 (24 px boxes), told apart by their icons
- [x] waived: "View Skills" shows numbers beside the skills - the Japanese is 技能閲覧 (view skills)
- [x] waived: "TIME00:12" on the save screen runs together - the same on the original disc
- [x] waived: a black screen with the page cursor after chapter 2's flight movie - the same on the original disc
- [x] waived: from a warped state, Move leads back to chapter 1 - the warp starts with a fresh game, not a game bug
