"""The proportional Latin font: fonts/vwf_8x12.png (32 cells of 8x12 a row, from 0x20) and fonts/widths.tsv.

    python -X utf8 tools/font.py width "Some text"     pixels a line takes in the game

write() makes the two binaries asm/vwf.asm includes; width() is the one place that measures English."""
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHEET = ROOT / "fonts" / "vwf_8x12.png"
WIDTHS = ROOT / "fonts" / "widths.tsv"
FIRST, LAST = 0x20, 0x7E
CELL = 12  # advance of a Shift-JIS character
TOKEN = re.compile(r"\[[^\]\n]*\]")


def widths():
    out = {}
    for line in WIDTHS.read_text(encoding="utf-8").split("\n"):
        if line:
            char, px = line.split("\t")
            out[char] = int(px)
    assert sorted(out) == [chr(c) for c in range(FIRST, LAST + 1)], "widths.tsv must list 0x20..0x7E"
    return out


def width(text, table=None):
    """Pixels of one line, codes left out."""
    table = table or widths()
    return sum(table.get(c, CELL) for c in TOKEN.sub("", text))


def write(out):
    """font.bin (95 glyphs, 12 rows of one byte) and widths.bin into out; returns their paths."""
    image = Image.open(SHEET).convert("1")
    table = widths()
    glyphs = bytearray()
    for code in range(FIRST, LAST + 1):
        x, y = (code - FIRST) % 32 * 8, (code - FIRST) // 32 * 12
        for row in range(12):
            bits = 0
            for col in range(8):
                if image.getpixel((x + col, y + row)):
                    bits |= 0x80 >> col
                    assert col < table[chr(code)], f"{chr(code)!r} is wider than its advance"
            glyphs.append(bits)
    out.mkdir(parents=True, exist_ok=True)
    (out / "font.bin").write_bytes(glyphs)
    (out / "widths.bin").write_bytes(bytes(table[chr(c)] for c in range(FIRST, LAST + 1)))
    return out / "font.bin", out / "widths.bin"


if __name__ == "__main__":
    if sys.argv[1:2] == ["width"]:
        print(width(" ".join(sys.argv[2:])))
    else:
        print(__doc__)
