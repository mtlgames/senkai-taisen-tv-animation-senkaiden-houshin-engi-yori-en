# Senkai Taisen: TV Animation Senkaiden Houshin Engi yori English translation

Unofficial English fan translation of **Senkai Taisen: TV Animation Senkaiden Houshin Engi yori** (PlayStation, Bandai,
2000): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Translated |
| Menus, items, skills, maps, battles, quizzes, system messages | Translated |
| Title screen and graphics with text | Translated; the framed logo 仙界大戦, emblems and talisman script stay as art |
| Name and password entry | Latin letters, up to 6 |
| Movies: voices, songs, written cards | English subtitles; the voices stay Japanese |
| Staff roll | Translated |

Passwords (the Japanese ones are replaced): 羊飼いの杖 `Staff`, 友好の証し `Amity`, 蓮の花ビラ `Lotus`, 黄家の紋章
`Crest`, 流星のかけら `Meteor`.

The patch applies to Track 1 of the dump below; the instructions come with it (`docs/release/README.md`). Tested in
the PCSX-Redux emulator, not on a console. Start from a cold boot: savestates made on the Japanese disc keep its text.

Known limits: the movie subtitles were taken down with speech recognition and readings of some staff names are not
documented, so both may hold mistakes; see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | unittest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/senkai-taisen-tv-animation-senkaiden-houshin-engi-yori-en
cd senkai-taisen-tv-animation-senkaiden-houshin-engi-yori-en
# copy your dump (.cue and both .bin tracks, Redump names) to rom/
#   Track 1: 710534496 bytes, SHA-1 93c3ec68ca454ae7e0ac4b98dbcccca5574ff7b9
#   Track 2: 35275296 bytes, SHA-1 59be72c7820949cef8f202850b32a06c4f501dfc
#   (the build refuses any other dump, see rom.sha1)
# unpack mkpsxiso 2.30 (github.com/Lameguy64/mkpsxiso) into tools/mkpsxiso/
python -X utf8 tools/build.py                          # -> build/senkai_en.cue + 2 .bin tracks
python -X utf8 tools/check.py                          # tests + text lint
```

The release zip (patch + README) is made by `python -X utf8 tools/release.py --version X.Y` after a QA round
(`docs/re/debug.md`); it needs xdelta3 in `tools/xdelta3/` and the PCSX-Redux setup of `AGENTS.md`.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to its rights holders and is included
only so the translation can be checked against it. The game is (c) Tsutomu Ano, Ryu Fujisaki / Shueisha, TV Tokyo,
Hoshin Project 1999, (c) Bandai 2000; this project is not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
