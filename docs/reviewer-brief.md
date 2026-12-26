# Translation reviewer brief - Senkai Taisen (PS1, 2000)

You review one part of a Japanese-to-English fan translation of an adventure/RPG on the 1999 Hoshin Engi anime.
Read-only: no edits, no git, no subagents. A tool has already enforced ids, control codes, encoding, line width and
glossary spellings: judge the translation. Return the report as your final message; the controller saves it.

## Inputs (in your prompt, or as paths)
- Pairs: every entry as `>> id | JP` and the English under it, with context lines (no `>>`). Read ALL of it, to the last
  line `## END - N entries`; state N in your report.
- `glossary.md` (rulings at the top), `docs/style-reference.md` (voices, fixed wordings), the route file in `docs/story/`.
- `[nl]` and `[n]` are line breaks, `[01][04]` a new page, both placed by a tool; `[0a 0100050000]` prints the hero's name.
  `鶚` in the Japanese is a heart. Speaker plates are `[04]Name` entries; the hero of route 5 has none.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say what it
  means. Yes/no choices and quiz facts must match their answers.
- Voice, against each speaker's row in the style reference: quirks, register and emotional intensity must come through, not be
  normalised into neutral prose.
- Jokes and wordplay that lost their punch; lines that read like translated Japanese; reveals given away early.
- Names or terms not in the glossary that are spelled two ways.

## Report
### Issues
#### Critical (meaning reversed, broken grammar round a code, wrong speaker, a puzzle or choice made wrong)
#### Important (clear mistranslation, inconsistency, a voice or joke lost)
#### Minor (style: these are deferred to one polish pass)
Each on one line: `id<TAB>problem in a few words<TAB>complete corrected English line`. The corrected line is applied as it
stands: write the whole entry with its codes, but without `[nl]` breaks (the tool makes them). ASCII plus `♥ ★ ○ ×`.
Report a line only if you would change it. Do not list praise.
### Assessment
`Approved` or `Needs fixes`, and one sentence why.
