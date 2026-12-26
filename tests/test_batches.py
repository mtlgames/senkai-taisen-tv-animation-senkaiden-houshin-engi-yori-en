"""Translation batches on this game's text format: codes, boxes, repeated texts, the checks before a merge."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import groups
import textfmt
import wrap

GLOSSARY = "| JP | EN | max | notes | Avoid |\n|---|---|---|---|---|\n| 妲己 | Dakki | | | Daji |\n"
SCRIPT = [
    {"id": "AV01_00.00.0010", "box": "name", "jp": "[04]妲己"},
    {"id": "AV01_00.00.0020", "box": "say", "jp": "妲己が来た！[nl]はやく！"},
    {"id": "AV01_00.00.0030", "box": "name", "jp": "[04]妲己"},
    {"id": "AV01_00.00.0040", "box": "say", "jp": "[0a 0100000000]を手に入れた!"},
    {"id": "AV01_00.00.0050", "box": "say", "jp": "妲己が来た！[nl]はやく！"},
    {"id": "AV01_00.00.0060", "box": "debug", "jp": "ログ"},
    {"id": "AV01_00.00.0070", "box": "plaque", "jp": "移動"},
]
GOOD = {"0010": "[04]Dakki", "0020": "Dakki is here![nl]Hurry!", "0040": "Obtained [0a 0100000000]!", "0070": "Move"}


class Batches(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        paths = {"ROOT": root, "TL": root / "work/tl", "SCRIPT": root / "script", "GLOSSARY": root / "glossary.md"}
        patch = mock.patch.multiple(batches, **paths)
        patch.start()
        self.addCleanup(patch.stop)
        paths["SCRIPT"].mkdir()
        paths["GLOSSARY"].write_text(GLOSSARY, encoding="utf-8")
        (paths["SCRIPT"] / "s.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
        self.run_tool("split")

    def run_tool(self, *args):
        self.printed = io.StringIO()
        with contextlib.redirect_stdout(self.printed):
            return batches.main(list(args))

    def answer(self, **changed):
        rows = GOOD | {k.lstrip("_"): v for k, v in changed.items()}
        (batches.TL / "b001.out.tsv").write_text(
            "".join(f"AV01_00.00.{k}\t{v}\n" for k, v in rows.items()), encoding="utf-8")

    def english(self, ident):
        return batches.index()[f"AV01_00.00.{ident}"].get("en")

    def test_split(self):
        rows = batches.read_tsv(batches.TL / "b001.tsv")
        self.assertEqual([r[0][-4:] for r in rows], list(GOOD))  # each text once, no log
        self.assertEqual(rows[1][1:4], ["妲己", "say", "264px x3"])
        self.run_tool("split")
        self.assertEqual(len(batches.existing()), 1)

    def test_merge_fills_the_copies(self):
        self.answer()
        self.assertEqual(self.run_tool("merge", "b001"), 0, self.printed.getvalue())
        self.assertEqual(self.english("0050"), GOOD["0020"])
        self.assertEqual(self.english("0030"), "[04]Dakki")
        self.assertEqual(self.run_tool("lint"), 0, self.printed.getvalue())
        fix = batches.ROOT / "fix.tsv"
        fix.write_text("AV01_00.00.0050\tDakki is here! Run!\n", encoding="utf-8")
        self.assertEqual(self.run_tool("fix", "fix.tsv"), 0)
        fix.write_text("AV01_00.00.0020\tDakki has come![nl]Hurry!\n", encoding="utf-8")
        self.assertEqual(self.run_tool("fix", "fix.tsv"), 0)
        self.assertEqual(self.english("0050"), "Dakki is here! Run!")  # its own wording stays

    def test_lint_wants_every_text(self):
        self.assertEqual(self.run_tool("lint"), 1)
        self.assertIn("0070: no English", self.printed.getvalue())
        self.assertNotIn("0060", self.printed.getvalue())

    def test_check(self):
        bad = {
            "_0020": ["Daji is here, Dakki!", "She is here!", "Dakki " + "wide" * 20, "Dakki……", "[04]Dakki is here!"],
            "_0040": ["Obtained it!", "[0a 0100000000]s are here"][:1],
            "_0010": ["Dakki"],
            "_0070": ["Move somewhere else"],
        }
        for key, texts in bad.items():
            for text in texts:
                self.answer(**{key: text})
                self.assertEqual(self.run_tool("check", "b001"), 1, text)
        self.answer(_0020="Dakki is here![nl]Look![01][04]Now hurry,[nl]all of you!")  # a page more
        self.assertEqual(self.run_tool("check", "b001"), 0, self.printed.getvalue())

    def test_auto(self):
        self.assertEqual(self.run_tool("auto"), 0)
        self.assertEqual(self.english("0030"), "[04]Dakki")
        self.assertFalse(self.english("0020"))

    def test_merge_breaks_lines(self):
        self.answer(_0020="Dakki is here!♥ " + "Run for it, all of you, before she sees us. " * 8)
        self.assertEqual(self.run_tool("merge", "b001"), 0, self.printed.getvalue())
        pages = self.english("0020").split(batches.PAGE)
        self.assertGreater(len(pages), 1)
        for page in pages:
            self.assertLessEqual(page.count("[nl]"), 2)
            self.assertRegex(page, r"[.!♥]$")  # whole sentences on every page


class Wrap(unittest.TestCase):
    def flow(self, box, en, ident="AV01_00.00.0010", jp="あ"):
        entry = {"id": ident, "box": box, "jp": jp}
        out = wrap.flow(entry, en)
        self.assertEqual(groups.problems(entry, out), [], out)
        return out

    def test_kept_when_it_fits(self):
        for text in ("Short.", "One.[nl]Two.", "[04]One.[nl]Two.[01][04]Three."):
            self.assertEqual(self.flow("say", text), text)

    def test_codes_stay_whole(self):
        out = self.flow("say", "Well now, " + "[0a 0100050000] and I " * 9 + "go.")
        self.assertEqual(out.count("[0a 0100050000]"), 9)

    def test_long_sentence(self):
        self.assertIn(wrap.PAGE, self.flow("say", "a long sentence with no end " * 12 + "here."))

    def test_description_keeps_its_fields(self):
        out = self.flow("program", "Spear[n]Stabs the enemy with a spear to deal damage", "EXE.000abc", "槍" + "　" * 20)
        self.assertTrue(out.startswith("Spear[n]Stabs"))
        self.assertEqual(out.count("[n]"), 2)

    def test_heart(self):
        self.assertEqual(textfmt.encode("Hi♥"), b"Hi\xea\x4c")


if __name__ == "__main__":
    unittest.main()
