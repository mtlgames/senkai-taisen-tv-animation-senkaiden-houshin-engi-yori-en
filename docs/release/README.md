# Senkai Taisen: TV Animation Senkaiden Houshin Engi yori - English translation v{VERSION}

Unofficial English fan translation of the PlayStation game (Bandai, 2000, SLPS-02736). You need your own dump of the
Japanese disc. This archive holds a patch and no game data. Do not share patched discs.

## What is in English

All story text, menus, maps, battles, quizzes and system messages; the pictures with writing on them; name and
password entry; the staff roll. Movies have English subtitles, voices and songs included. The voices stay Japanese.

## Your dump

The disc has two tracks. The patch applies to **Track 1** only; Track 2 (audio) stays as it is.

| Track | Size (bytes) | CRC32 | SHA-1 |
|---|---|---|---|
| 1 | 710,534,496 | 30DB7AA3 | 93c3ec68ca454ae7e0ac4b98dbcccca5574ff7b9 |
| 2 | 35,275,296 | 266D946C | 59be72c7820949cef8f202850b32a06c4f501dfc |

Track 1 before the patch: {BASE}

Track 1 after the patch: {PATCHED}

## How to patch

1. Copy your `.cue` and both `.bin` files to a new folder.
2. Apply `Senkai_Taisen_Houshin_Engi_EN_v{VERSION}.xdelta` to the **Track 1** `.bin`, with
   [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher/releases) or xdelta3:

       xdelta3 -d -B 710534496 -s "Original (Track 1).bin" Senkai_Taisen_Houshin_Engi_EN_v{VERSION}.xdelta "Patched (Track 1).bin"

3. Give the patched file the original Track 1's file name, so that your `.cue` finds it.
4. Load the `.cue` in your emulator.

## Playing

- Tested in the PCSX-Redux emulator. Not tested on a console.
- **Start from a cold boot** and use the game's own memory-card saves. Savestates made on the Japanese disc carry the
  Japanese text with them.
- Circle confirms, cross cancels.
- Names and passwords are typed in Latin letters, up to 6 of them.

## Passwords

The Japanese passwords are replaced by these:

| Japanese | Type |
|---|---|
| 羊飼いの杖 (shepherd's staff) | Staff |
| 友好の証し (token of friendship) | Amity |
| 蓮の花ビラ (lotus petal) | Lotus |
| 黄家の紋章 (Ko family crest) | Crest |
| 流星のかけら (shooting star shard) | Meteor |

## Known limits

- The movie subtitles were taken down by ear with speech recognition: a line may be wrong.
- Readings of some staff names in the staff roll are not documented and may be wrong.
- The framed title logo 仙界大戦, emblems on clothes, script on talismans and writing burned into the movie pictures
  stay Japanese (the movies have English subtitles for it).
- Place labels too narrow for the English name are shortened on four maps.

Found a problem? Report it on the project's GitHub page, with a memory-card save if you have one.

## Credits

Translation and hacking made with extensive AI assistance (Claude by Anthropic, reviews by OpenAI Codex). Fonts: see
`docs/fonts.md` in the project's repository (SIL OFL 1.1 and Apache 2.0). Game: (c) Tsutomu Ano, Ryu Fujisaki /
Shueisha, TV Tokyo, Hoshin Project 1999, (c) Bandai 2000. This project is not affiliated with them.

Support the translator: <https://ko-fi.com/minhnhattonthat>
