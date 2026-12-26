# Story reviewer brief - Senkai Taisen (PS1, 2000)

You read one chapter of a Japanese-to-English fan translation straight through, the way a player meets it, judging what the
per-batch review (single lines) can't see. Read-only: no edits, no git, no subagents. Return the report as your
final message.

## Inputs (in your prompt)
- The chapter: `>> id | speaker | JP` / `EN`. Read ALL of it, to its last line `## END - N entries`; state N. Blocks (the part of
  the id before the last dot) are places; the order of the blocks is not always the story's. The speaker is the
  last name plate: the hero of a route speaks without a plate, so the tag can be wrong. `鶚` is a heart, `[nl]` a line
  break, `[01][04]` a new page, `[0a 0100050000]` the hero's name. Repeated lines (the same scene reached another way) are normal.
- `docs/style-reference.md` (voices, fixed wordings), the rulings of `glossary.md`, the chapter's route notes.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; questions and answers, choices and replies fit; callbacks and references use the same
  words; who knows what stays coherent; nothing gives a later reveal away.
- Voice: each character sounds like the same person all chapter and like their row in the style reference. Name the line
  where a voice drifts or goes neutral.
- Emotion: anger, grief and comedy are as strong as in the Japanese; a running gag keeps its punch line.
- Accuracy where a line breaks one of the above.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker, a choice that misleads)
#### Important (voice drift, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each on one line: `id<TAB>problem in a few words<TAB>complete corrected English line`. The line is applied as it stands: the whole
entry with its codes, but without `[nl]` (a tool makes the breaks). ASCII plus `♥ ★ ○ ×`. Only what you would change.
### Assessment
`ok` (no Critical/Important) or `issue`, and one sentence why.
