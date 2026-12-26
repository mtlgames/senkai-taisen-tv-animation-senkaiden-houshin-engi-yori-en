# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/vwf_8x12.png`, `fonts/widths.tsv` | own work: drawn for a sibling project of the same author (`falcata-astran-pardma-no-monshou-en`, `tools/font_en.py`) | MIT, same as this repo | yes | all Latin text of the program (`asm/vwf.asm`) | widths as a table |
| `fonts/KaushanScript-Regular.ttf` | <https://github.com/google/fonts/tree/main/ofl/kaushanscript> (main, 2026-12-26) | SIL OFL 1.1, (c) 2011 Pablo Impallari, Igino Marini | yes | redrawn brush lettering: chapter cards, names, signs | none |
| `fonts/BarlowCondensed-SemiBold.ttf` | <https://github.com/google/fonts/tree/main/ofl/barlowcondensed> | SIL OFL 1.1, (c) 2017 The Barlow Project Authors | yes | redrawn plain text: menus, credits, posters | none |
| `fonts/Bangers-Regular.ttf` | <https://github.com/google/fonts/tree/main/ofl/bangers> | SIL OFL 1.1, (c) 2010 The Bangers Project Authors | yes | redrawn shouts, minigame banners | none |
| `fonts/CaveatBrush-Regular.ttf` | <https://github.com/google/fonts/tree/main/ofl/caveatbrush> | SIL OFL 1.1, (c) 2015 Google Inc. | yes | redrawn handwriting | none |
| `fonts/FugazOne-Regular.ttf` | <https://github.com/google/fonts/tree/main/ofl/fugazone> | SIL OFL 1.1, (c) 2011 LatinoType Limitada, reserved names "Fugaz", "Fugaz One" | yes | the manga logo | none |
| `fonts/Almendra-Bold.ttf` | <https://github.com/google/fonts/tree/main/ofl/almendra> | SIL OFL 1.1, (c) 2011-2012 Ana Sanfelippo, reserved name "Almendra" | yes | the closing screen | none |
| `fonts/Fondamento-Regular.ttf` | <https://github.com/google/fonts/tree/main/ofl/fondamento> | SIL OFL 1.1 | yes | small shop signs | none |
| `fonts/YujiBoku-Regular.ttf` | <https://github.com/google/fonts/tree/main/ofl/yujiboku> | SIL OFL 1.1 | yes | ink lettering on signs | none |
| `fonts/PermanentMarker-Regular.ttf` | <https://github.com/google/fonts/tree/main/apache/permanentmarker> | Apache 2.0, (c) 2010 Font Diner, Inc. | yes | marker lettering | none |

The redraws use these fonts only to draw pictures; licence texts: `fonts/LICENSE-OFL-1.1.txt`, `fonts/LICENSE-Apache-2.0.txt`.
