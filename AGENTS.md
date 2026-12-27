# Senkai Taisen: TV Animation Senkaiden Houshin Engi yori (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`; the directory holding it: `SKILL=$(python tools/skill.py)`). Read it before ROM, text or QA work.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`        -> `build/senkai_en.cue` + `(Track 1).bin` + `(Track 2).bin` (checks the dump against `rom.sha1` first)
- Test builds: `tools/build.py --text marker` (every string shows its id), `stress`, `wide`, `jp` -> `build/senkai_<kind>.cue`; several may run at once.
- Boxes:    `python -X utf8 tools/groups.py check` (width gate; group, pixels, lines per string in `tools/groups.py`, shots in `docs/boxes.tsv`). Batches: `python -X utf8 tools/batches.py` (split, check, merge, lint, fit; `fix FILE` changes single lines).
- Redraws:  `python -X utf8 tools/gfx.py check|render [ID]` (code in `graphics/`). Reviews by codex: `tools/review.py batch|story|verdicts|fixes`. Speakers and branches of the script: `tools/flow.py [check]`; movie cue sheet: `tools/movies.py`. Translation proof: `tools/phase6.py`.
- Tour:     `python -X utf8 tools/debug/tour.py av10_003 --rom marker=build/senkai_marker.cue` (`--keys`, `--inject`, `--poke`: `docs/re/debug.md`)
- QA runs:  `python -X utf8 tools/debug/qa.py play|view|maps|movies|menus|left|japanese|sheets` (`docs/re/debug.md`, "QA runs"), `tools/debug/pictures.py`; proof: `tools/phase8.py`.
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this; new clone: `git config core.hooksPath tools/hooks`)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/senkai_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Skill script from any shell: `python -X utf8 tools/skill.py <script>.py <args>`
- Warp:     `python -X utf8 tools/debug/regen.py` (every scene + saves + viewer; states in `work/states/`). One scene: `emu.py <cue> --script tools/debug/warp.lua --var "SCENE='av10_003'" --debugger --frames 11600`. Any string in the game's box: `python -X utf8 tools/debug/view.py av10_003 all`. Saves: `tools/debug/save.py`. Never ask the user to play to a scene.
- Release:  `python -X utf8 tools/release.py --version 1.0 --force` -> `release/*.zip` (build, gates, patch, verify; needs a QA round of this build; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/Senkai Taisen - TV Animation Senkaiden Houshin Engi yori (Japan).cue` + 2 track .bin files (SLPS-02736; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked files: `work/tree/`, layout `work/layout.xml` (made by the build; never edit in place, the identity test packs it).
- Emulator and tools: this repo's own copies (gitignored; `python -X utf8 tools/skill.py fetch_emu.py <name>`; each `tools/<name>/SOURCE.txt` has the URL):
  - `tools/pcsx/`: PCSX-Redux QA fork `qa-3`, <https://github.com/mtlgames/pcsx-redux/releases/download/qa-3/pcsx-redux-qa-f22bab49-win64.zip>; BIOS `psx-bios` -> `tools/bios/scph5500.bin`
  - `mkpsxiso` v2.30, `armips` v0.11.0, `xdelta3` v3.1.0
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/*.json` (from `python -X utf8 tools/textfmt.py dump`; codec there, bytecode in `tools/vm.py`). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
