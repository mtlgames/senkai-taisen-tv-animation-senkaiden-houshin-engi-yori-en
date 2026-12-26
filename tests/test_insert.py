"""Text insertion: moving a script keeps its structure, unchanged text gives unchanged files, nothing is lost."""
import struct
import sys
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import insert  # noqa: E402
import marker  # noqa: E402
import reloc  # noqa: E402
import scripts  # noqa: E402
import textfmt  # noqa: E402
import vm  # noqa: E402

TREE = textfmt.TREE


def outline(b):
    """The script as a list of instructions, offsets replaced by the number of the instruction they point at."""
    seen, errors = vm.disasm(b)
    texts = {start for start, _, _ in textfmt.runs(b, seen)}
    seen = {(start, mode): item for (start, mode), item in seen.items() if mode != "text" or start in texts}
    starts = {start: n for n, start in enumerate(sorted({s for s, _ in seen}))}
    names = {start for start, _, e in textfmt.script_entries(b, "x") if e["box"] == "name"}
    out = []
    for (start, mode), (end, kind, _, _) in sorted(seen.items(), key=lambda i: i[0][0]):
        if start in texts:
            out.append("text")
            continue
        raw = bytearray(b[start:end])
        if raw[0] == 0x95 and end + 7 in names:  # the width of this name's box follows the name: check_file looks at it
            raw[-1] = 0
        targets = []
        if kind == "op":
            for position, target in reloc.pointers(b, start, mode):
                raw[position - start:position - start + 2] = b"\0\0"
                targets.append(starts.get(target, ("data", target - max(s for s in starts if s <= target))))
        out.append((bytes(raw), targets))
    return errors, out


def check_file(path):
    """Problems of one AV file: rebuilt with its own text, then with every line at three lengths."""
    bad = []
    entries, bodies = {}, {}
    for i, _, data, _ in scripts.chunks(path):
        ident = f"{path.stem}.{i:02x}"
        bodies[ident] = data[4:]
        for _, _, e in textfmt.script_entries(data[4:], ident):
            if e["box"] != "unused":  # nothing points at it, so only its Japanese bytes tell it is text
                entries[e["id"]] = e
    same, over = insert.av_file(path, {k: e["jp"] for k, e in entries.items()})
    if same != path.read_bytes():
        bad.append(f"{path.name}: the original text does not give the original file")
    for n, (ident, b) in enumerate(bodies.items()):
        texts = {k: marker.text(e, 7, (0.4, 1.0, 2.0)[n % 3]) for k, e in entries.items() if k.startswith(ident + ".")}
        try:
            new = insert.chunk_body(b, ident, texts)
        except reloc.Unknown as e:
            bad.append(f"{ident}: {e}")
            continue
        if outline(new) != outline(b):
            bad.append(f"{ident}: the structure changed")
        written = [(start, e) for start, _, e in textfmt.script_entries(new, ident) if e["box"] != "unused"]
        if len(written) != len(texts):
            bad.append(f"{ident}: {len(texts)} texts went in, {len(written)} came out")
        for start, e in written:
            if e["box"] == "name" and new[start - 11:start - 8] == b"\x95\0\0" and new[start - 8] != insert.name_cells(e["jp"]):
                bad.append(f"{e['id']}: a name box of {new[start - 8]} for {e['jp']}")
    return bad


def main_body(name):
    d = (TREE / "SCP" / "MAIN" / f"{name}.BIN").read_bytes()
    return d[4:4 + int.from_bytes(d[2:4], "big")]


def loose_words(b):
    """{(opcode, position in it): [words, words that hit the start of an instruction]} of the words pointers() skips."""
    seen, _ = vm.disasm(b)
    starts = {start for start, _ in seen}
    out = {}
    for (start, mode), (end, kind, op, _) in seen.items():
        if kind != "op":
            continue
        first = start + (2 if mode == "text" else 1)
        known = {at + i for at, _ in reloc.pointers(b, start, mode) for i in (-1, 0, 1)}
        for at in range(first + 2 * bool(vm.ARGS[op]), end - 1):
            if at not in known and at - first < 40:
                count = out.setdefault((op, at - first), [0, 0])
                count[0] += 1
                count[1] += vm.u16(b, at) > 0x40 and vm.u16(b, at) in starts
    return out


def check_main(name):
    b, new = main_body(name), None
    entries = [e for _, _, e in textfmt.script_entries(b, name, main=True) if e["box"] != "unused"]
    new = insert.chunk_body(b, name, {e["id"]: marker.text(e, 7, 0.4) for e in entries}, main=True)
    return [] if outline(new) == outline(b) else [f"{name}: the structure changed"]


@unittest.skipUnless((TREE / textfmt.EXE).is_file(), "no unpacked disc: run tools/build.py first")
class Insert(unittest.TestCase):
    def test_main_scripts(self):
        self.assertEqual([p for name in insert.RELOCATED for p in check_main(name)], [])

    def test_no_offset_is_overlooked(self):
        """An operand that hits an instruction's start nearly every time is an offset pointers() must move."""
        total = {}
        for name in insert.RELOCATED:
            for key, (n, hits) in loose_words(main_body(name)).items():
                count = total.setdefault(key, [0, 0])
                count[0] += n
                count[1] += hits
        self.assertEqual([f"{op:02X}+{at}" for (op, at), (n, hits) in total.items() if n > 3 and hits > 0.8 * n], [])

    def test_maps(self):
        """The walkable maps: their own text changes nothing; new text comes out whole and moves no instruction."""
        path = TREE / textfmt.MAPS
        entries = {k: e for k, e in insert.load().items() if k.startswith("AMAP.")}
        self.assertEqual(insert.map_file(path, {k: e["jp"] for k, e in entries.items()}, insert.Report()),
                         path.read_bytes())
        texts = {k: "Yes No" if e["box"] == "yesno" else "The far bank" if e["box"] == "place" else marker.text(e, 7, 2.0)
                 for k, e in entries.items()}
        report = insert.Report()
        with tempfile.TemporaryDirectory() as folder:
            new = Path(folder) / path.name
            new.write_bytes(insert.map_file(path, texts, report))
            self.assertEqual(report.long, [])
            pairs = list(zip(scripts.maps(path), scripts.maps(new), strict=True))
            for (n, _, old, _), (m, _, data, room) in pairs:
                self.assertEqual(n, m)
                self.assertLessEqual(len(data), room)
                self.assert_map(old[4:], data[4:], f"AMAP.{n:02x}", texts)

    def assert_map(self, a, b, ident, texts):
        """b is the map a with the texts in it: every instruction that shows a text finds the new one, a text that
        followed its instruction is skipped or runs up to the same byte, and all other bytes are as they were."""
        spans = {start: (end, e) for start, end, e in textfmt.map_entries(a, ident) if e["id"] in texts}
        same, found = bytearray(b"\1" * len(a)), set()
        for start, (end, e) in spans.items():
            same[start:end] = bytes(end - start)
            if e["box"] in ("place", "yesno"):
                found.add(start)
                self.assertEqual(b[start:end].decode("cp932").rstrip("　 "), texts[e["id"]], e["id"])
        for (start, mode), (end, kind, op, args) in textfmt.map_code(a).items():
            if kind != "op" or mode == "text" or op not in (0x0E, 0x0F, *vm.CHOICES):
                continue
            targets = [t for t, what in vm.decode(a, start + 1, op)[1] if what == "text" and t in spans]
            if not targets:
                continue
            for at, target in reloc.pointers(a, start, mode):
                if target not in spans:
                    continue
                found.add(target)
                same[at:at + 2] = b"\0\0"
                new, stop = vm.u16(b, at), spans[target][0]
                want = textfmt.encode(texts[spans[target][1]["id"]]) + insert.END
                self.assertEqual(b[new:new + len(want)], want, spans[target][1]["id"])
                if target == end and new == target:
                    self.assertEqual(new + len(want), stop)
                elif target == end:
                    self.assertEqual(b[end:end + 5], b"\x2a\x01\x00" + stop.to_bytes(2, "little"))
        self.assertEqual(found, set(spans), ident)
        self.assertEqual([i for i in range(len(a)) if same[i] and a[i] != b[i]], [], ident)

    def test_scenarios(self):
        with ProcessPoolExecutor(8) as pool:
            bad = [b for found in pool.map(check_file, scripts.files(TREE)) for b in found]
        self.assertEqual(bad, [])

    def test_grown_file_keeps_its_images(self):
        path = scripts.files(TREE)[0]
        texts = {k: v for k, v in marker.texts("stress").items() if k.startswith(path.stem + ".")}
        old, (new, over) = path.read_bytes(), insert.av_file(path, texts)
        self.assertEqual(over, [])
        self.assertGreater(len(new), len(old))
        tables = [struct.unpack("<512I", b[:2048]) for b in (old, new)]
        for n in range(1, 512, 2):
            if tables[0][n] * 2048 < len(old) and tables[0][n] > tables[0][n - 1] > 0:
                a, b = (t[n] * 2048 for t in tables)
                self.assertEqual(old[a:a + 2048], new[b:b + 2048], f"image archive after chunk {n // 2}")

    def test_program_in_place(self):
        exe = (TREE / textfmt.EXE).read_bytes()
        texts = {k: e["jp"] for k, e in insert.load().items() if k.startswith("EXE.")}
        report = insert.Report()
        new, used = insert.program(exe, texts, report)
        self.assertEqual((new == exe, used, report.long), (True, 0, []))


if __name__ == "__main__":
    unittest.main()
