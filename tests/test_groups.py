"""Text groups: every string has one, the pixel lint finds what does not fit, the layout step."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import groups
import textfmt

LONG = "The quick brown fox jumps over the lazy dog, then naps in the sun for a while"


def entry(box, jp="あ", ident="AV01_00.00.0000"):
    return {"id": ident, "box": box, "jp": jp}


class Groups(unittest.TestCase):
    def test_every_string_has_a_group(self):
        for e in groups.entries():
            name = groups.group(e)
            if name is None:
                self.assertIn(e["box"], groups.PLAIN, e["id"])
            else:
                self.assertIn(name, groups.BOX, e["id"])

    def test_lint_finds_a_long_line_in_every_group(self):
        seen = {}
        for e in groups.entries():
            seen.setdefault(groups.group(e), e)
        seen.pop(None)
        self.assertEqual(set(seen), set(groups.BOX), "groups without a string, or without a size")
        for name, e in seen.items():
            self.assertTrue(groups.problems(e, LONG), name)

    def test_lint(self):
        say = entry("say")
        self.assertEqual(groups.problems(say, "One.[nl]Two.[nl]Three.[04]Four."), [])
        self.assertEqual(len(groups.problems(say, "One[nl]Two[nl]Three[nl]Four")), 1)
        hero = "[0a 0100050000]"
        self.assertEqual(groups.width(hero + "ab"), groups.INSERTED[hero] + groups.width("ab"))
        door = dict(entry("program", "はい　　いいえ"), id="EXE.005974")
        self.assertEqual(groups.problems(door, "Yes No"), [])
        self.assertIn(groups.font.width(groups.layout(door, "Yes No")[:-2]), range(60, 65))  # mid いいえ: 48 + 18 px, and 2.5
        yesno = entry("yesno", "はい　いいえ")
        self.assertEqual(groups.problems(yesno, "Yes No"), [])
        self.assertTrue(groups.problems(yesno, "Certainly No"))
        self.assertTrue(groups.problems(yesno, "Yes"))
        stored = groups.layout(yesno, "Yes No")
        self.assertLessEqual(len(textfmt.encode(stored)), 12)
        self.assertIn(groups.font.width(stored[:-2]), range(48, 53))
        self.assertEqual(groups.layout({"id": "EXE.0bf76c", "box": "program", "jp": "決定"}, "OK"), "   OK")
        self.assertTrue(groups.problems(entry("place"), "x" * 22))

    def test_no_word_alone_on_a_last_line(self):
        say = {"id": "AV01_00.00.0010", "box": "say", "jp": "あ"}
        cases = {
            "Fugen, is it? My, I've landed an unexpectedly big[nl]one...": "Fugen, is it? My, I've landed an unexpectedly[nl]big one...",
            "What?[nl]Dakki!!": "What?[nl]Dakki!!",  # a break on purpose
            "One.[01][04]Two.": "One.[01][04]Two.",
            "Dakki!!": "Dakki!!",
        }
        for en, want in cases.items():
            self.assertEqual(groups.layout(say, en), want)

    def test_layout(self):
        caption = entry("win0f_0", "[06 050009000500]霊穴付近の小川")
        self.assertTrue(groups.layout(caption, "[06 050009000500]Hi").startswith("[06 05000b000500]"))
        wide = groups.layout(caption, "[06 050009000500]The quick brown fox jumps over the lazy dog")
        self.assertLess(int(wide[8:10], 16), 4)
        narration = entry("win0f_0", "[06 050001000200]あ")
        self.assertEqual(groups.layout(narration, "[06 050001000200]Hi"), "[06 050001000200]Hi")
        desc = next(e for e in groups.entries() if groups.group(e) == "skill_desc")
        self.assertEqual(groups.layout(desc, "Hits all[n]foes."), "Hits all".ljust(32) + "foes.")
        self.assertEqual(len(textfmt.encode(groups.layout(desc, "a[n]b[n]c"))), 65)


if __name__ == "__main__":
    unittest.main()
