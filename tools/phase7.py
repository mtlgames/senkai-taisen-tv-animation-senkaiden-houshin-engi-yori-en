"""phase7.py: the proof that everything is inserted and fits (docs/status.json, phase 7). Exit 0 only when all pass:

    build.py                 the English build, redrawn graphics included, with nothing TOO LONG
    check.py                 tests (on that build) and the text lint: control codes, glossary
    phase6.py                every line translated and inside its box, graphics, movies, story reviews
    writes                   the build changes the program only where listed here, the panel game only in its text and
                             its renderer's first two instructions, the battle models only in their redrawn pictures,
                             and no file outside the text and graphics folders;
                             the audio track is the original's
    polish                   docs/polish.md has no open line
"""
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT =Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import gfx  # noqa: E402
import hmd  # noqa: E402
import insert  # noqa: E402
import textfmt  # noqa: E402
import textheight  # noqa: E402

LOAD = textfmt.EXE_BASE  # address of file offset 0
# what asm/*.asm may write in the program: addresses, end excluded
ASM = (
    (0x800198CC, 0x800198DC, "battle message counters"),
    (0x80028290, 0x80028294, "width of the turns banner"),
    (0x8002DDD4, 0x8002DDE4, "battle message counters"),
    (0x8002E514, 0x8002E524, "battle message counters"),
    (0x8002ED1C, 0x8002ED30, "sign width"),
    (0x8002ED4C, 0x8002ED50, "sign frame"),
    (0x8002F324, 0x8002F340, "sign width and frame"),
    (0x8002F36C, 0x8002F370, "sign place"),
    (0x8002F374, 0x8002F378, "sign place"),
    (0x8002F470, 0x8002F490, "sign width and frame"),
    (0x8002F4B8, 0x8002F4BC, "sign place"),
    (0x8002F4C4, 0x8002F4C8, "sign place"),
    (0x800313FC, 0x80031410, "sign width"),
    (0x80031448, 0x8003144C, "isle label place"),
    (0x80031798, 0x800317A4, "place of 'No items'"),
    (0x8003BA58, 0x8003BA5C, "end of a place name"),
    (0x8003218C, 0x800324C8, "name entry: limit, default name, kanji groups"),
    (0x80032A0C, 0x80033180, "name entry: kanji groups, default name, accepted name, buttons"),
    (0x80034E50, 0x80035CD4, "the proportional renderer"),
    (0x80035DA4, 0x80035ED4, "string loops"),
    (0x800377E0, 0x80037A2C, "choices"),
    (0x80037FF8, 0x800380A4, "centred text"),
    (0x8003C7D0, 0x8003CC1C, "speaker name"),
    (0x8003ECC4, 0x8003ECC8, "save list rows"),
    (0x80040638, 0x80040904, "centred lines, two letters a tick"),
    (0x80046AC4, 0x80046BC8, "text at a cell"),
    (0x8004D0A8, 0x8004D4A8, "name entry"),
    (0x8004E448, 0x8004E470, "string loop"),
    (0x8005062C, 0x80050630, "text end"),
    (0x800524D0, 0x800524F4, "string loop"),
    (0x800544BC, 0x800544C0, "two letters a tick"),
    (0x80065518, 0x800656F8, "movie subtitles"),
    (0x80065CDC, 0x80065CE4, "movie subtitles"),
    *((0x80086C1C + n * 0xA0 + at, 0x80086C1C + n * 0xA0 + at + 2, "plaque width")
      for n in range(12) for at in (0x08, 0x2C, 0x4C)),
    *((row + at, row + at + size, "title menu width") for row in (0x8008CAA4, 0x8008CB04, 0x8008CB64)
      for at, size in ((0x0C, 2), (0x22, 1))),
    (0x80087464, 0x80087468, "name box width"),
    (0x8009FE60, 0x800A1810, "stat label places"),
    *((piece + textheight.HEIGHT, piece + textheight.HEIGHT + 2, "height of a text sprite")
      for piece in textheight.pieces((textfmt.TREE / textfmt.EXE).read_bytes())),
    (0x800AE4D0, 0x800AE678, "name box columns"),
    (0x800BA000, insert.POOL[0], "new code, fonts and cues over unused kanji glyphs"),
)
FOLDERS = ("SCP/", "TIM/", "MINIHK/TIM/", "MINIKT/TIM/", "MINISP/TIM/", "MINIYZ/TIM/")


def differences(a, b):
    assert len(a) == len(b), f"size {len(a)} -> {len(b)}"
    return [i for i in range(len(a)) if a[i] != b[i]]


def writes():
    tree, gen, en = textfmt.TREE, ROOT / "work/gen", ROOT / "work/en"
    out = []
    original, patched, final = (p.read_bytes() for p in (tree / textfmt.EXE, gen / textfmt.EXE, en / textfmt.EXE))
    stray = [LOAD + i for i in differences(original, patched) if not any(lo <= LOAD + i < hi for lo, hi, _ in ASM)]
    if stray:
        out.append(f"asm writes outside the listed ranges: {[hex(a) for a in stray[:8]]} ({len(stray)} bytes)")
    text = [range(lo, hi) for lo, hi in textfmt.EXE_RANGES]
    text.append(range(insert.POOL[0] - LOAD, insert.POOL[1] - LOAD))
    pointers = {at + k for refs in insert.references(original).values() for kind, *places in refs
                for at in places for k in range(4 if kind == "word" else 2)}
    stray = [i for i in differences(patched, final) if i not in pointers and not any(i in r for r in text)]
    if stray:
        out.append(f"text writes outside text, pool and pointers: {[hex(LOAD + i) for i in stray[:8]]}")
    name = "MINIYZ/MINIYZ.BIN"
    renderer = insert.YZ_RENDERER - insert.OVERLAY_BASE
    text = [range(lo, hi) for lo, hi in textfmt.OVERLAYS["MINIYZ"]] + [range(renderer, renderer + 8)]
    stray = [i for i in differences((tree / name).read_bytes(), (en / name).read_bytes())
             if not any(i in r for r in text)]
    if stray:
        out.append(f"{name}: writes outside its text and renderer: {[hex(i) for i in stray[:8]]}")
    gfx.modules()  # fills REDRAWS
    for rel in hmd.FILES:
        if (en / rel).is_file():
            old = np.frombuffer((tree / rel).read_bytes(), np.uint8)
            new = np.frombuffer((en / rel).read_bytes(), np.uint8)
            allowed = np.zeros(len(old), bool)
            for number, file, _, _, (at, w, h, _, _) in hmd.survey():
                if file == rel and number + hmd.FIRST in gfx.REDRAWS:
                    allowed[at:at + 2 * w * h] = True
            if len(old) != len(new) or ((old != new) & ~allowed).any():
                out.append(f"{rel}: writes outside its redrawn pictures")
    other = [rel for rel in sorted(p.relative_to(en).as_posix() for p in en.rglob("*") if p.is_file())
             if rel not in (textfmt.EXE, name, *hmd.FILES) and not rel.startswith(FOLDERS)]
    if other:
        out.append(f"changed files outside the text and graphics folders: {other}")
    if (ROOT / "build/senkai_en (Track 2).bin").read_bytes() != build.TRACK2.read_bytes():
        out.append("the audio track changed")
    return out


def main():
    for script in ("tools/build.py", "tools/check.py", "tools/phase6.py"):
        done = subprocess.run([sys.executable, "-X", "utf8", script], cwd=ROOT, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(f"{'FAILED' if done.returncode else 'ok':7s}{script}")
        if done.returncode:
            print((done.stdout + done.stderr)[-3000:])
            return 1
    found = writes()
    print(f"{'FAILED' if found else 'ok':7s}writes", *found, sep="\n")
    open_lines = [n for n, line in enumerate((ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines(), 1)
                  if line.startswith("- [ ]")]
    print(f"{'FAILED' if open_lines else 'ok':7s}polish" + (f": open lines {open_lines[:10]}" if open_lines else ""))
    return 1 if found or open_lines else 0


if __name__ == "__main__":
    sys.exit(main())
