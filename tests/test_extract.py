"""Phase 4: every extracted string encodes back to its bytes, the script decodes whole, and no Japanese is left out."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work" / "tree"
sys.path.append(str(ROOT / "tools"))
import scripts  # noqa: E402
import textfmt  # noqa: E402
import vm  # noqa: E402

# two or more Shift-JIS kana in a row (hiragana, katakana, the long-vowel mark)
KANA = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81\x5b){2,}")
# u16 tables of character codes in the program (ASCII and kana conversion, font order): codes, not strings
CODE_TABLES = ((0xB43C0, 0xB4700), (0xB6F00, 0xB7200))


@unittest.skipUnless((TREE / textfmt.EXE).is_file(), "no unpacked disc (run tools/build.py)")
class Extract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = list(textfmt.sources(TREE))

    def test_roundtrip(self):
        count = 0
        ids = [e["id"] for _, parts in self.sources for _, _, spans in parts for _, _, e in spans]
        self.assertEqual(len(ids), len(set(ids)))
        for _, parts in self.sources:
            for name, b, spans in parts:
                last = 0
                for start, end, entry in spans:
                    self.assertGreaterEqual(start, last, f"{entry['id']} overlaps the entry before it")
                    last = end
                    tail = b"\x1b\x00" if b[end - 2:end] == b"\x1b\x00" else b""
                    self.assertEqual(textfmt.encode(entry["jp"]) + tail, b[start:end], entry["id"])
                    count += 1
        self.assertGreater(count, 19000)

    def test_scenario_chunks_decode_whole(self):
        """Every byte of every chunk is an instruction, a character or the number table: no text can hide in code."""
        for f in scripts.files(TREE):
            for index, _, data, _ in scripts.chunks(f):
                b = data[4:]
                seen, errors = vm.disasm(b)
                self.assertEqual(errors, {}, f"{f.name} chunk {index}")
                self.assertEqual(vm.covered(b, seen).count(0), 0, f"{f.name} chunk {index}")
                spans = sorted({(start, item[0]) for (start, _), item in seen.items()})
                for (_, end), (start, _) in zip(spans, spans[1:]):
                    self.assertLessEqual(end, start, f"{f.name} chunk {index}: instructions overlap at {start:X}")

    def test_no_japanese_left_out(self):
        for _, parts in self.sources:
            for name, b, spans in parts:
                if name.startswith("MINI"):  # the rest of an overlay is images and sound
                    ranges = textfmt.OVERLAYS[name]
                elif name == "EXE":
                    ranges = textfmt.EXE_RANGES
                else:
                    ranges = ((0, len(b)),)
                inside = bytearray(len(b))
                for start, end, _ in spans:
                    inside[start:end] = b"\x01" * (end - start)
                for lo, hi in ranges:
                    for m in KANA.finditer(b, lo, hi):
                        self.assertEqual(inside[m.start():m.end()].count(0), 0,
                                         f"{name} {m.start():X}: {m.group().decode('cp932')} is not extracted")

    def test_program_japanese_is_in_the_ranges(self):
        """A string of kana anywhere else in the program would mean a missing range."""
        exe = (TREE / textfmt.EXE).read_bytes()
        outside = [hex(m.start()) for m in re.finditer(KANA.pattern.replace(b"{2,}", b"{3,}"), exe)
                   if not any(lo <= m.start() < hi for lo, hi in textfmt.EXE_RANGES + CODE_TABLES)]
        self.assertEqual(outside, [])

    def test_script_files_are_current(self):
        stored = {e["id"]: e["jp"] for p in textfmt.SCRIPT.rglob("*.json")
                  for e in json.loads(p.read_text(encoding="utf-8"))}
        fresh = {e["id"]: e["jp"] for _, parts in self.sources for _, _, spans in parts for _, _, e in spans}
        self.assertEqual(stored, fresh, "run python -X utf8 tools/textfmt.py dump")


if __name__ == "__main__":
    unittest.main()
