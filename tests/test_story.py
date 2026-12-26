"""The story pass: its chapters name speakers and branches, a report counts only for the text it is about, and the movies'
cue sheet is complete."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches
import flow
import movies
import review
import textfmt


class Chapters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            assert batches.chapters(ROOT / "docs/synopsis.md", Path(folder)) == 0
            cls.text = {p.name[:2]: p.read_text(encoding="utf-8") for p in sorted(Path(folder).glob("*.txt"))}

    def test_speakers(self):
        self.assertIn(">> AV01_00.00.00a0 | 普賢真人 = Fugen Shinjin | ", self.text["01"])
        self.assertIn(">> AV01_00.00.00ee | 太公望 = Taikobo | ", self.text["01"])

    def test_branches(self):
        """The talk menu in Kyo Village: the peddler's lines and the farewell are alternatives."""
        scene = self.text["01"].split("### AV01_00.0d\n")[1].split("### ")[0]
        self.assertIn(">> AV01_00.0d.00cc |  | 行商人Ｃ\n   Peddler C\n   => AV01_00.0d.024f\n", scene)
        self.assertIn('-- after choosing "Peddler C" (AV01_00.0d.00cc) @009b\n>> AV01_00.0d.024f | 行商人Ｃ = Peddler C', scene)
        self.assertRegex(scene, r'-- after choosing "Move" \(AV01_00\.0d\.00c0\) @0082 > if [^\n]*\n>> AV01_00\.0d\.042a')

    def test_instructions_in_screen_order(self):
        for first, second in batches.TOGETHER:
            text = self.text["17"]
            self.assertRegex(text, rf"-- shown together\n>> {first} [^\n]*\n[^\n]*\n>> {second} ")
            self.assertEqual(text.count(f">> {second} "), 1)

    def test_movies_are_a_chapter(self):
        self.assertIn(">> B15-07 | Fugen | 21.84-25.6 s | ", self.text["18"])

    @unittest.skipUnless((textfmt.TREE / textfmt.EXE).is_file(), "no unpacked disc (run tools/build.py)")
    def test_flow_is_current(self):
        self.assertEqual(flow.build(), flow.OUT.read_text(encoding="utf-8"))


class Plates(unittest.TestCase):
    def test_whole_plate_is_the_term(self):
        entry = {"id": "AV02_00.00.0000", "box": "name", "jp": "[04]霊獣さま"}
        self.assertEqual(batches.problems(entry, "[04]Spirit Beast", batches.glossary()), [])
        for wrong in ("[04]Spirit Beast-sama", "[04]Reiju"):
            self.assertTrue(batches.problems(entry, wrong, batches.glossary()), wrong)


class Reports(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(review, "STORY", Path(folder.name))
        patch.start()
        self.addCleanup(patch.stop)
        for name in ("chapters", "reports"):
            (review.STORY / name).mkdir()
        self.chapter = review.STORY / "chapters/01_a.txt"
        self.chapter.write_text(">> AV01_00.00.0010 |  | あ\n   Ah.\n## END - 1 entries\n", encoding="utf-8")

    def report(self, body, stamp=None):
        (review.STORY / "reports/01_a.md").write_text(
            f"{review.STAMP}{stamp or review.sha1(self.chapter)}, reviewed by codex\n\n{body}", encoding="utf-8")
        return review.reviewed(self.chapter)

    def test_only_a_clean_report_of_this_text_passes(self):
        good = "### Issues\n#### Minor\nAV01_00.00.0010\tflat\tAah.\n### Assessment\n`ok`: all 1 entries read.\n"
        self.assertIsNone(self.report(good))
        self.assertTrue(self.report(good, stamp="0" * 40))
        self.assertTrue(self.report(good.replace("Minor", "Important")))
        self.assertTrue(self.report(good.replace("`ok`", "`issue`")))
        self.assertTrue(self.report("### Issues\n"))
        self.assertIsNone(self.report(good))
        self.chapter.write_text(self.chapter.read_text(encoding="utf-8").replace("Ah.", "Oh."), encoding="utf-8")
        self.assertTrue(review.reviewed(self.chapter))  # the text changed after its review


class Movies(unittest.TestCase):
    def test_sheet(self):
        self.assertEqual(movies.problems(movies.cues()), [])

    def test_rules(self):
        cue = dict(zip(movies.HEAD, ("X-01", "STR/B/15", "speech", "0.5", "2.5", "Fugen", "妲己だ", "It's Dakki.", "")))
        with mock.patch.object(movies, "TREE", ROOT / "no such folder"):
            self.assertEqual(movies.problems([cue]), [])
            for change in ({"to": "1.3"}, {"from": "?"}, {"en": ""}, {"en": "It's Daji."}, {"speaker": ""},
                           {"en": "It's Dakki, " * 9}, {"kind": "voice"}):
                self.assertTrue(movies.problems([cue | change]), change)
            self.assertTrue(movies.problems([cue, cue | {"id": "X-02", "from": "2.0"}]))

    def test_every_stretch_is_accounted_for(self):
        """Taikobo's last cries (B/15) and the end of Dakki's song (B/03) were missing, and nothing noticed."""
        rows = movies.cues()
        if movies.TREE.exists():  # a clip's end is only known from its file
            for ident in ("B15-09", "B03-08"):
                left = [r for r in rows if r["id"] != ident]
                self.assertTrue(any("nothing said about" in p for p in movies.problems(left)), ident)
        left = [r for r in rows if r["id"] != "B15-07"]
        self.assertIn(("STR/B/15", 21.5, 25.8), movies.unheard(left))
        with mock.patch.object(movies, "TREE", ROOT / "no such folder"):
            quiet = dict(zip(movies.HEAD, ("X-n1", "STR/B/15", "none", "0", "2", "", "", "", "")))
            self.assertTrue(movies.problems([quiet]))
            self.assertEqual(movies.problems([quiet | {"note": "roars"}]), [])


if __name__ == "__main__":
    unittest.main()
