"""The panel game's rules in our font (asm/miniyz.asm): the built renderer run on a CPU emulator.

The screen needs a won round to show up in the game, so the built program and overlay are loaded into unicorn and the
overlay's entry point is called with each inserted string; the text canvas it draws is read back. Needs a build.
"""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import font  # noqa: E402
import textfmt  # noqa: E402

EXE, OVERLAY = ROOT / "work/gen/SLPS_027.36", ROOT / "work/en/MINIYZ/MINIYZ.BIN"
RENDER, CANVAS, STRIDE, BACK = 0x80149FB0, 0x8014BA50, 160, 0x801F0000


def render(at, column, row):
    """(canvas rows of 320 pixel values, the string) after the renderer drew the string at overlay offset `at`."""
    import unicorn
    from unicorn.mips_const import UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_A2, UC_MIPS_REG_RA, UC_MIPS_REG_SP
    cpu = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
    cpu.mem_map(0, 0x200000)  # the CPU reads 0x80000000.. as physical 0..
    exe, overlay = EXE.read_bytes(), OVERLAY.read_bytes()
    cpu.mem_write(textfmt.EXE_BASE + 0x800 - 0x80000000, exe[0x800:])
    cpu.mem_write(0x134480, overlay)
    for register, value in ((UC_MIPS_REG_A0, 0x80134480 + at), (UC_MIPS_REG_A1, column), (UC_MIPS_REG_A2, row),
                            (UC_MIPS_REG_RA, BACK), (UC_MIPS_REG_SP, 0x801FF000)):
        cpu.reg_write(register, value)
    cpu.emu_start(RENDER, BACK, count=2_000_000)
    canvas = cpu.mem_read(CANVAS - 0x80000000, STRIDE * 256)
    pixels = [[canvas[y * STRIDE + x // 2] >> 4 * (x & 1) & 15 for x in range(320)] for y in range(256)]
    return pixels, overlay[at:overlay.index(0, at)].decode("ascii")


@unittest.skipUnless(EXE.is_file() and OVERLAY.is_file(), "no build")
class Rules(unittest.TestCase):
    def test_every_letter_lands(self):
        for at in (0x318, 0x340, 0x364, 0x388):
            pixels, text = render(at, 1, 2)
            plain = text.replace("\\1", "").replace("\\0", "")
            ink = [x for y in range(32, 48) for x in range(320) if pixels[y][x]]
            left, width = 14, font.width(plain)
            self.assertTrue(ink, text)
            self.assertGreaterEqual(min(ink), left, text)
            self.assertLess(max(ink), left + width, text)
            self.assertGreater(max(ink), left + width - 12, text)
            self.assertFalse(any(pixels[y][x] for y in range(256) if not 32 <= y < 48 for x in range(320)), text)


if __name__ == "__main__":
    unittest.main()
