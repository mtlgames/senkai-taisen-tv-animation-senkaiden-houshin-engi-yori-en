# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon not started (phase 0 setup done 2026-12-26). Last build: identity repack, no translation yet.
- **Done:** emulator, BIOS and tools fetched; self-check (boot, input, Lua) passes; guard hook blocks the canary in session; `tools/build.py` repacks both tracks byte-identical (`tests/test_identity.py`), which already covers phase 3's disc-level done-when. Boot route `tools/routes/boot.txt` reaches the title menu (封神開始 / 封神再開).
- **Next:** phase 1 per the skill: earlier patches and docs, then encoding, pointers, compression, control codes and the graphics-text survey into `docs/re/`. Unexamined leads from the file list only: `SLPS_027.36` (EXE), `SCP/` (`SCP/1..9/AV*.BIN` large, `SCP/MAIN/S*.BIN` small, probably scripts), four minigame overlays with their own TIMs (`MINIHK`, `MINIKT`, `MINISP`, `MINIYZ`), `TIM/`, `STR/` movies, `XA/` audio.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
