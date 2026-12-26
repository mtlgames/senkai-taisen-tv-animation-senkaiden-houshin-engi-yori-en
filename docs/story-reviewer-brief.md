# Story reviewer brief - Senkai Taisen (PS1, 2000)

You read one chapter of a Japanese-to-English fan translation straight through, the way a player meets it, judging what the
per-batch review (single lines) can't see. Read-only: no edits, no git, no subagents. Return the report as your
final message.

## Inputs (in your prompt)
- The chapter. Read ALL of it, to its last line `## END - N entries`; state N. Format:
  - `### AV01_00.07` - a scene (a place). Scenes stand in the order of the route notes, a place visited twice at its first
    visit. "(not placed by the route notes)" = optional or generic; judge it by itself.
  - `>> id | plate = plate in English | JP`, the English under it. The plate is the name shown with the line. **`?X`**: no
    plate is drawn with this line, X was only the last one: the speaker is the hero (route 5: always), or the line is a
    system message; decide from the Japanese. `X/Y`: the plate depends on the way here. The route notes list plates that
    lie on purpose (transformations) and one slip of the original.
  - `-- path` - from here on the lines are only seen on this branch: `after choosing "..." (id)`, `if`/`else` a story flag
    has a value, `case`, `random`. `-- every visit` ends it. **Lines under different choices, or under `if` and `else`, of
    the same `@place` are alternatives: never judge them as one conversation.** Nested branches are joined with ` > `.
  - `=> id` under a choice: the first line shown after picking it.
  - `-- shown together` - program strings the game shows as one message, in this order.
  - `鶚` is a heart, `[nl]` a line break, `[01][04]` a new page, `[0a 0100050000]` the hero's name. Repeated lines (the
    same scene reached another way) are normal.
  - The movie chapter has cues instead: `id | speaker | from-to s | JP`; its English is a subtitle: at most 2 lines of 40
    letters and 18 letters a second. The Japanese was heard by two speech recognisers, `?` and notes mark what stayed
    unclear: if a line makes no sense as heard, say what was probably said. `###` are separate clips, not one story.
- `docs/style-reference.md` (voices, fixed wordings), the rulings of `glossary.md`, the chapter's route notes.
- `docs/story-rulings.md`: findings of earlier reviews the project decided against, with the reason. Do not raise them again
  unless the reason is wrong; then say why.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; questions and answers, choices and replies fit; callbacks and references use the same
  words; who knows what stays coherent; nothing gives a later reveal away.
- Voice: each character sounds like the same person all chapter and like their row in the style reference. Name the line
  where a voice drifts or goes neutral. Name plates follow the glossary.
- Emotion: anger, grief and comedy are as strong as in the Japanese; a running gag keeps its punch line.
- Accuracy where a line breaks one of the above.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker, a choice that misleads, meaning reversed)
#### Important (a player would notice: clear mistranslation, voice drift, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (you would word it better, but a player loses nothing)
Each on one line: `id<TAB>problem in a few words<TAB>complete corrected English line`. The line is applied as it stands: the whole
entry with its codes, but without `[nl]` (a tool makes the breaks). ASCII plus `♥ ★ ○ ×`. Only what you would change; write
nothing under a heading without findings.
### Assessment
`ok` (no Critical/Important) or `issue`, then one sentence why, with the number of entries read.
