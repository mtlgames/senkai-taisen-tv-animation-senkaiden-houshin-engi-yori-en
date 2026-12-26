"""One row more for every menu and label sprite that shows a line of text.

The program's sprite layouts cut 12 rows of a text line starting one row above it (v = 16 n - 1), so the line's 12th
row, where g, j and y end, was never shown: "Hotengyo" read "Hotenquo". The Japanese letters stop above that row.
The canvas lines are 16 rows apart, so the 13th row is still the sprite's own line. build.py writes the patches as
work/gen/textheight.asm (included by asm/vwf.asm); phase7.py takes the same list as allowed writes."""
import struct

BASE = 0x8000F800
LAYOUTS = (0x80080000, 0x800B0000)  # where the sprite layout lists lie
HEIGHT = 0x0A  # offset of h in a 32-byte piece: kind, repeat, u, v, w, h, dx, dy, ..., [11] 128, [12] -1


def pieces(exe):
    """Addresses of the pieces cut from the text canvas (VRAM x 832.., rows 256..511) that are 12 rows high."""
    out = []
    for a in range(LAYOUTS[0], LAYOUTS[1] - 32, 4):
        _, _, u, v, w, h, _, _, _, _, _, shade, end = struct.unpack_from("<13h", exe, a - BASE)
        if 832 <= u < 1024 and 256 <= v + 1 < 512 and v % 16 == 15 and h == 12 and 0 < w <= 320 \
                and shade == 128 and end == -1:
            out.append(a)
    return out


def write(out, exe):
    lines = [f".org 0x{a + HEIGHT:08x}\n.halfword 13\n" for a in pieces(exe)]
    (out / "textheight.asm").write_text("".join(lines), encoding="ascii")
