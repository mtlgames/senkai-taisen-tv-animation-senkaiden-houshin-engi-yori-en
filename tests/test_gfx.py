"""The image compressor and the English redraws (tools/prs.py, tools/gfx.py, graphics/*.py)."""
import random
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
import prs  # noqa: E402


class Compressor(unittest.TestCase):
    def test_roundtrip(self):
        rnd = random.Random(7)
        noise = bytes(rnd.randrange(256) for _ in range(700))
        cases = [b"", b"\0", b"ab", bytes(5000), noise, noise * 5, b"\1\2\3" * 900, b"\1\2\3\4" * 2100 + noise,
                 bytes(rnd.choice(b"\0\0\0\1\2") for _ in range(3000))]
        for data in cases:
            self.assertEqual(prs.decompress(prs.compress(data)), data)

    def test_no_larger_than_the_games_own(self):
        buf = (gfx.TREE / "TIM/S06.BIN").read_bytes()
        for _k, p, data in prs.items(buf, 0):
            new = prs.compress(data)
            self.assertEqual(prs.decompress(new), data)
            self.assertLessEqual(len(new), struct.unpack_from("<I", buf, p + 8)[0])


class Redraws(unittest.TestCase):
    def test_every_surveyed_image_is_redrawn_or_kept(self):
        self.assertEqual(gfx.check(), 0)

    def test_untouched_image_is_byte_identical(self):
        for row in gfx.survey():
            rel, base, _item, off = gfx.places()[int(row["id"])][0]
            tim = gfx.load(int(row["id"]))
            if base is None:
                self.assertEqual((gfx.TREE / rel).read_bytes()[off:off + tim.length], tim.bytes())


if __name__ == "__main__":
    unittest.main()
