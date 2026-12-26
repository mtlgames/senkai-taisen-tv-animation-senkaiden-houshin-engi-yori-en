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
