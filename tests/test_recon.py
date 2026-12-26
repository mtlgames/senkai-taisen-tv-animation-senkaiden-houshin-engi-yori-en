"""The facts docs/re/ rests on, checked against the unpacked disc."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work" / "tree"
sys.path.append(str(ROOT / "tools"))
import prs  # noqa: E402
import scripts  # noqa: E402

EXE = TREE / "SLPS_027.36"


def at(address):
    return address - 0x80010000 + 0x800


@unittest.skipUnless(EXE.is_file(), "no unpacked disc (run tools/build.py)")
class Recon(unittest.TestCase):
    def test_script_chunks(self):
        found = [(f.name, c) for f in scripts.files(TREE) for c in scripts.chunks(f)]
        self.assertEqual(len(found), 404)
        for name, (index, _off, data, room) in found:
            with self.subTest(file=name, chunk=index):
                self.assertEqual(data[:2], b"\x40\x00")
                self.assertEqual(len(data), 4 + int.from_bytes(data[2:4], "big"))  # length is the body's
                self.assertLessEqual(len(data), room)

    def test_every_archive_decompresses_to_images(self):
        archives = items = 0
        for f in sorted(TREE.rglob("*")):
            if not f.is_file() or f.relative_to(TREE).parts[0] in ("XA", "STR"):
                continue
            buf = f.read_bytes()
            for base in prs.find(buf):
                if buf[base + 8:base + 12] == b"\x00\x00\x00\x00":
                    continue
                total = struct.unpack_from("<I", buf, base + 12)[0]
                got = list(prs.items(buf, base))
                if got:
                    archives += 1
                    items += len(got)
                    self.assertLessEqual(base + total, len(buf), f.name)
        self.assertGreater(archives, 850)
        self.assertGreater(items, 8000)

    def test_font_and_tables(self):
        exe = EXE.read_bytes()
        self.assertEqual(struct.unpack_from("<H", exe, at(0x800C3BC0))[0], 0x8140)  # ASCII space
        glyph_a = at(0x800AF888) + 24 * (0x8260 - 0x824F)  # full-width A
        self.assertTrue(any(exe[glyph_a:glyph_a + 24]))
        self.assertEqual(struct.unpack_from("<I", exe, at(0x800C4E30) + 4 * 0x28)[0], 0x80051308)  # call


if __name__ == "__main__":
    unittest.main()
