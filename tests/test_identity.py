"""Unpack + repack with no edits gives back both tracks of the dump, byte for byte."""
import filecmp
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402


@unittest.skipUnless(build.TRACK2.is_file(), "no dump in rom/")
class Identity(unittest.TestCase):
    def test_repack_is_identical(self):
        build.check_rom.check()  # the "original" is the dump named in rom.sha1, not whatever sits in rom/
        build.unpack()
        out = ROOT / "work" / "identity"
        build.pack(build.LAYOUT, out, "identity")
        for n in (1, 2):
            with self.subTest(track=n):
                self.assertTrue(filecmp.cmp(out / f"identity (Track {n}).bin",
                                            build.ROM / f"{build.NAME} (Track {n}).bin", shallow=False))


if __name__ == "__main__":
    unittest.main()
