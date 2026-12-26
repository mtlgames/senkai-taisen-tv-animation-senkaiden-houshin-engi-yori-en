"""The image compressor and the English redraws (tools/prs.py, tools/gfx.py, graphics/*.py)."""
import random
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
import hmd  # noqa: E402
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

    def test_a_copy_keeps_its_own_place_in_video_memory(self):
        gfx.modules()
        moved = 0
        for ident in (11, 14, 16, 64, 65):  # one picture, several files, each loading it somewhere else
            new, spots = gfx.draw(ident).bytes(), gfx.places()[ident]
            for rel, base, item, off in spots:
                buf = (gfx.TREE / rel).read_bytes()
                if base is not None:
                    p = base + struct.unpack_from("<I", buf, base + 16 + 4 * item)[0]
                    buf = prs.decompress(buf[p + 12:p + 12 + struct.unpack_from("<I", buf, p + 8)[0]])
                out = bytearray(buf)
                gfx.put(out, off, new)
                a, b, want = gfx.Tim(buf[off:]), gfx.Tim(bytes(out[off:])), gfx.Tim(new)
                self.assertEqual((a.head, a.clut, a.pix_head), (b.head, b.clut, b.pix_head))
                self.assertTrue((b.px == want.px).all())
                self.assertEqual((buf[:off], len(buf)), (bytes(out[:off]), len(out)))
                moved += b.pix_head != want.pix_head
        self.assertGreater(moved, 0)

    def test_untouched_image_is_byte_identical(self):
        for row in gfx.survey():
            ident = int(row["id"])
            tim = gfx.load(ident)
            if ident >= hmd.FIRST:  # a texture inside a battle model, wrapped as a TIM
                self.assertEqual(hmd.tim_bytes(ident - hmd.FIRST), tim.bytes())
                continue
            rel, base, _item, off = gfx.places()[ident][0]
            if base is None:
                self.assertEqual((gfx.TREE / rel).read_bytes()[off:off + tim.length], tim.bytes())


if __name__ == "__main__":
    unittest.main()
