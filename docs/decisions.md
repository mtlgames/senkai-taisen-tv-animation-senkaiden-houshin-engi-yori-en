# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-26 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). Owner's standing answer. |
| D2 | 2026-12-26 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. Owner's standing answer. |
| D3 | 2026-12-26 | Credits | stay Japanese, translate | English. Owner's standing answer. |
| D4 | 2026-12-26 | Abbreviations | engine work first (default), abbreviate | Engine work first; abbreviate only as a flagged last resort. Skill default, not asked. |
| D5 | 2026-12-26 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the original Japanese logo stays only if it has no official English version. Owner's standing answer. |
| D6 | 2026-12-26 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. |
| D7 | 2026-12-26 | Existing saves or savestates | - | None provided; build the debug tool. |
| D8 | 2026-12-26 | Review agent | claude, codex, opencode, antigravity | `codex`, run with the skill's `scripts/review_agent.py`. Set by the harness, which wins over this table. |
| D9 | 2026-12-26 | Publishing | - | Commit and push to main at each phase end. Never `gh release create`, never change the repo's visibility: the run ends at a built and verified release zip. |
| D10 | 2026-12-26 | Movies with burned-in Japanese (STR/B 01, 09, 10, 11, 12, 15) | re-encode the movies, draw subtitles at run time, leave | Not asked (unattended run). Subtitles drawn at run time in the empty band under the 320x176 picture: no movie frames in the patch. Texts and times in `docs/re/movies.tsv`; engine work in phase 7. The owner may overrule. |
| D11 | 2026-12-26 | Images that keep their Japanese | redraw all, keep art | Follows D5: the framed logo stays (no official English version); costume emblems, the one-character seal 封 on rocks, wing marks, seal script on spheres and talismans are art, not text to read (21 rows marked "kept" in `docs/re/graphics.tsv`). Everything else is redrawn. |
| D12 | 2026-12-26 | Names with two official forms, forms of address | - | Viz's manga spellings as listed on Wikipedia; 師匠 "Teacher" against 御主人 "Master"; プリンちゃん "Pudding-chan"; 疾ッ "Go!!"; stat labels Atk/Def/Eva/Elm are the only abbreviations (24 px boxes, D4). |
| D13 | 2026-12-26 | Icon tiles of one kanji (16 px) | letters, three-letter abbreviations, pictograms | Pictograms by meaning (mountain, drop, flame, swirl, person, gem, shield ...): D4 rules out abbreviations and a word does not fit. |
| D14 | 2026-12-26 | Staff roll | - | English, Western name order (D3). Voice actors in their established spellings; staff names whose reading is not documented are read the usual way and may be wrong. |
