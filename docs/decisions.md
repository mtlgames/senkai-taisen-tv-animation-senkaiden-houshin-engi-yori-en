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
| D15 | 2026-12-26 | Marks in backgrounds that look like writing (graphics rows 168, 208, 334) | redraw, leave | Strokes without a readable character even at 8x zoom are decoration and stay; anything readable is redrawn (the big medicine jar 佛手 now reads "Citron"). Phase 8 checks them on screen. |
| D16 | 2026-12-26 | Terms from the phase 6 review | - | マヒ is "stun / stunned" everywhere; the peach 仙桃・豊満 is "Homan Sento" (豊満 read as a name, no translation of the pun); イモ屋 "Potato Seller"; 霊獣さん/さま on a name plate is "Spirit Beast", no honorific. |
| D17 | 2026-12-26 | Voices in the movies | leave, subtitles | Subtitles (skill default for voiced movies), drawn like the captions of D10: plain outlined text, the voice below the picture, burned-in text above it. Songs, too. 38 of 47 movies; cue sheet `docs/re/movies.tsv`. Heard by speech recognition (two passes, the second over every gap and clip ending), three lines corrected by the harness's reviewer from the recording: the owner or a Japanese speaker may correct it. |
| D18 | 2026-12-26 | Name entry button 初期 (`EXE.0bf764`, 24 px) | "Init", "Reset" (27 px) | "Init" for now, a flagged exception to D4: widen the button column in phase 7 and make it "Reset". Done 2026-12-27: it reads "Reset" (the button text starts 4 px earlier). |
| D19 | 2026-12-27 | Subtitles on the `STR/T` and `STR/V` movies | draw over the framed picture, clear the lower band | The lower band of the screen around the picture is cleared for the voice line and restored from the surrounding pattern; the title band above is left alone. |
| D20 | 2026-12-27 | Name entry and passwords in English | keep kana, Latin letters | Latin pages; name and passwords up to 6 letters (Japanese: 4 and 6 characters); default "Sosho"; passwords 羊飼いの杖 "Staff", 友好の証し "Amity", 蓮の花ビラ "Lotus", 黄家の紋章 "Crest", 流星のかけら "Meteor" (the whole names do not fit 6 letters); the README must list them (phase 9). |
| D21 | 2026-12-27 | Place signs and menu plaques too narrow for English names | shorten the names, widen the boxes | Widened (D4): sign frames follow the real width of the name and stay on the screen; the plaques of the Talk/Move menus are 8 px wider (`asm/signs.asm`). Only the labels of the isles on four maps are fixed boxes without room: "Training Site", "Exit Isle", "Otenkun Isle" there. |
| D22 | 2026-12-27 | Empty item list on the map | "You have no items", "No items" | "No items", moved to where the first item stands: the text ran over the seam between the columns. |
| D23 | 2026-12-27 | Words inside the battle models (`HMD/`) | redraw, keep | Follows D5 and D11: 斬 "Slash!", 動くな！ "Don't move!", 五光石 on the ball "Gokoseki", 最大瞬間風速 "Peak gust" are redrawn (15 textures); seal script on talismans, the imprint 番天 and the 泡 on a fish's sash stay as art. |
| D24 | 2026-12-27 | Texts a player can never see (test menu `main_01`, the unused stone-throwing game, unused list entries) | translate, leave | The program's strings are translated; the developers' test menu stays Japanese: nothing in the game leads there. |
