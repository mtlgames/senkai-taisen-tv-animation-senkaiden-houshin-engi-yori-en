"""Text groups: the box each string of script/ is drawn in, and how much fits (docs/boxes.tsv has the proof shots).

    python -X utf8 tools/groups.py check          width gate: every group has a box and a shot, every English line fits
    python -X utf8 tools/groups.py list           strings per group
    python -X utf8 tools/groups.py widest GROUP   the longest English lines of a group, in pixels

group(entry) names the group, problems(entry, en) is the pixel lint tools/batches.py uses, too. Pixels are those of
the font (tools/font.py); tokens in brackets draw nothing, except the names code 0A inserts.
"""
import json
import re
import subprocess
import sys
from collections import namedtuple
from pathlib import Path

import font
import textfmt

ROOT = Path(__file__).resolve().parents[1]
BOXES = ROOT / "docs" / "boxes.tsv"
PLAIN = ("debug", "unused", "namegrid", "savekey")  # nothing to translate

# px: the widest line; lines: per page; size: bytes per line (a fixed field) or None; last: px of the last line when
# the button cursor stands in it
Box = namedtuple("Box", "px lines size last", defaults=(1, None, None))
BOX = {
    "say": Box(264, 3, last=248),
    "name": Box(110),
    "choice": Box(264),
    "title_menu": Box(174),      # with its 99 px of leading spaces; the frame (asm/signs.asm) ends 177 px in
    "plaque": Box(60),           # 63 free (asm/signs.asm), centred in 60
    "caption": Box(264, 3),
    "narration": Box(264, 12),
    "window2": Box(264, 3, last=248),
    "photo": Box(264, 3),
    "pause": Box(264, 4),
    "map_help": Box(264, 3, last=248),
    "yesno": Box(78, size=12),
    "door_yesno": Box(84),       # at the doors of the maps; the highlight of "No" lies 46 to 86 px in
    "place": Box(116, size=21),
    "map_prompt": Box(74),       # after the place name: 190 in all
    "record": Box(60, size=11),
    "battle_quote": Box(264, 3, last=248),
    "class": Box(57),
    "skill_name": Box(60),
    "skill_desc": Box(192, 3, 32),
    "item_name": Box(82),
    "item_desc": Box(96, 2, 16),
    "battle_command": Box(62),
    "battle_banner": Box(192, size=32),
    "battle_label": Box(48),     # the popup's sprite: the frame is wider
    "stat": Box(24),
    "equip_head": Box(60),
    "equip_list": Box(72),
    "equip_help": Box(252),
    "quiz": Box(264, 3, last=248),
    "no_items": Box(84),         # one column of the list (asm/signs.asm)
    "entry_title": Box(250),
    "entry_box": Box(118),       # with the entered name in front: 190 in all
    "entry_side": Box(28),
    "reward": Box(110),
    "save": Box(250),
    "save_list": Box(252),
    "save_place": Box(84),
    "staff_roll": Box(250, 3),
    "minigame": Box(224),        # its own renderer, patched to our font (asm/miniyz.asm)
}
# the program's strings by file offset
EXE = (
    (0x0087C, 0x009A4, "battle_quote"), (0x00A98, 0x00AB0, "class"), (0x00ABC, 0x03F74, "skill"),
    (0x03FB4, 0x0454C, "item"), (0x045D4, 0x045EC, "battle_command"), (0x04B34, 0x04B50, "battle_banner"),
    (0x04B68, 0x04B68, "battle_label"), (0x05004, 0x05078, "equip_help"), (0x050DC, 0x050E8, "equip_head"),
    (0x050F4, 0x05104, "equip_list"), (0x05114, 0x05120, "equip_head"), (0x0519C, 0x0590C, "quiz"),
    (0x05944, 0x05944, "save_place"), (0x05960, 0x05960, "map_prompt"), (0x05974, 0x05974, "door_yesno"),
    (0x05AF8, 0x05AF8, "no_items"), (0x05B0C, 0x05B24, "entry_title"), (0x05B44, 0x05B5C, "entry_box"),
    (0x05B74, 0x05B74, "yesno"), (0x05B84, 0x05C0C, "reward"), (0x05DFC, 0x05DFC, "reward"),
    (0x06250, 0x06380, "save_place"), (0x06908, 0x06924, "save_list"), (0xBF2C0, 0xBF2E0, "class"),
    (0xBF2E8, 0xBF5E4, "skill"), (0xBF5EC, 0xBF614, "item"), (0xBF660, 0xBF690, "stat"),
    (0xBF6F8, 0xBF750, "save_place"), (0xBF75C, 0xBF75C, "record"), (0xBF764, 0xBF784, "entry_side"),
    (0xBF790, 0xBF790, "reward"),
)
WINDOWS = {"win0e_0": "pause", "win0f_2": "window2", "win0f_3": "map_help"}
INSERTED = {"[0a 0100050000]": 60, "[0a 0100000000]": 110}  # the widest hero name and reward
PRINTF = {"%s": 60, "%d": 18}
SAVE_ROW = (12, 12, 84, 60, 42)  # save list row EXE.006908: file, chapter, place, hero, play time
PAGE = "[04]"  # clears the box


def group(entry):
    """The group of a script entry, None for what is not translated."""
    box, ident = entry["box"], entry["id"]
    if box in PLAIN:
        return None
    if ident in ("AV09_00.07.023b", "AV09_00.07.0257"):
        return "title_menu"
    if box in WINDOWS:
        return WINDOWS[box]
    if box == "win0f_0":
        if ident.startswith("S07"):
            return "photo"
        at = re.search(r"\[06 0500(..)00", entry["jp"])
        return "caption" if at and int(at.group(1), 16) >= 4 else "narration"
    if box == "table":
        if ident.startswith("S14"):
            return "staff_roll"
        return "yesno" if ident == "S11.0946" else "save"
    if box != "program":
        return box
    if ident.startswith("MINI"):
        return "minigame"
    at = int(ident.split(".")[1], 16)
    name = next((n for lo, hi, n in EXE if lo <= at <= hi), None)
    size = len(textfmt.TOKEN.sub("", entry["jp"]))
    if name == "skill":
        return "skill_desc" if size >= 16 else "skill_name"  # names: at most 5
    if name == "item":
        return "item_desc" if size >= 12 else "item_name"
    return name


def second_answer(entry):
    """Where the second of two answers starts, in pixels: the highlight has a fixed place on each half."""
    return font.CELL * entry["jp"].index("いいえ")


def width(line):
    """Pixels of one line of English or marker text, codes included."""
    px = sum(INSERTED.get(t, 0) for t in textfmt.TOKEN.findall(line))
    line = textfmt.TOKEN.sub("", line)
    for code, room in PRINTF.items():
        px += room * line.count(code)
        line = line.replace(code, "")
    return px + font.width(line)


def pages(en):
    """[[line, ...], ...] as the box shows them."""
    return [p.replace("[n]", "[nl]").split("[nl]") for p in en.split(PAGE) if textfmt.TOKEN.sub("", p).strip()]


def problems(entry, en):
    """What does not fit, as sentences."""
    name = group(entry)
    if name is None:
        return []
    box, out = BOX[name], []
    if name in ("map_prompt", "entry_box"):
        en = en.replace("%s", "")
    if name in ("yesno", "door_yesno") and en:
        first, *rest = en.split()
        if len(rest) != 1 or font.width(first + " ") > second_answer(entry):
            return [f"needs two short words, the first within {second_answer(entry)} px"]
        en = layout(entry, en)
    for page in pages(en):
        if len(page) > box.lines:
            out.append(f"{len(page)} lines on a page, {name} has {box.lines}")
        for n, line in enumerate(page):
            room = box.last if box.last and n == box.lines - 1 else box.px
            plain = textfmt.TOKEN.sub("", line)
            px = width(line)
            if name == "save_list" and line.count("%s") == len(SAVE_ROW):
                px += sum(SAVE_ROW) - PRINTF["%s"] * len(SAVE_ROW)
            if px > room:
                out.append(f"{px} px, {name} has {room}: {plain[:40]}")
            if box.size and len(textfmt.encode(line.replace("[nl]", ""))) > box.size:
                out.append(f"{len(textfmt.encode(line))} bytes, {name} has {box.size}: {line[:40]}")
    return out


def pull_down(lines, fits):
    """The lines with no word alone on the last one: it gets the last word of the line above. A break that was made on
    purpose (the word had room above) stays. fits(line, n) says whether a line fits as line n."""
    *head, above, last = [""] * (2 - len(lines)) + [textfmt.TOKEN.sub(lambda m: m[0].replace(" ", "\0"), x) for x in lines]
    rest, _, word = above.rpartition(" ")
    n = len(lines) - 1
    if len(last.split()) != 1 or not textfmt.TOKEN.sub("", last).strip() or not textfmt.TOKEN.sub("", rest).strip():
        return lines
    if fits(f"{above} {last}".replace("\0", " "), n - 1):
        return [x.replace("\0", " ") for x in (*head, f"{above} {last}")] if above[-1].isalpha() and last[0].islower() else lines
    if "[" in word.replace("[0a", "") or not fits(f"{word} {last}".replace("\0", " "), n):
        return lines
    return [x.replace("\0", " ") for x in (*head, rest, f"{word} {last}")]


def even(entry, en):
    """Wrapped text without a word alone on the last line of a page. Done here and not in script/: the breaks there are
    the reviewed ones, and the same words stand on each page."""
    name = group(entry)
    if name not in ("say", "narration", "window2", "quiz", "item_desc"):
        return en
    box, nl = BOX[name], "[n]" if entry["box"] == "program" else "[nl]"

    def fits(line, n):
        room = box.last if box.last and n == box.lines - 1 else box.px
        return width(line) <= room and not (box.size and len(textfmt.encode(line)) > box.size)

    out = []
    for page in re.split(r"(\[04\]|\[\\m\])", en):  # both start a new page, \m in the program's strings
        body = page
        while body.endswith(nl):
            body = body[:-len(nl)]
        out.append(nl.join(pull_down(body.split(nl), fits)) + page[len(body):])
    return "".join(out)


def aim(before, word, jp, start):
    """before + spaces + word, the word in the middle of the place where the Japanese one stood (`start` pixels in)."""
    at = max(0, start + (font.CELL * len(jp) - font.width(word)) / 2)
    gap = at - font.width(before)
    wide = max(0, int(gap // font.CELL))  # full-width spaces: two bytes for 12 pixels, where bytes are counted
    return before + "\u3000" * wide + " " * max(0, round((gap - wide * font.CELL) / font.width(" "))) + word


def layout(entry, en):
    """The text as the inserter stores it: captions centred by their width, the second of two answers moved into its
    half, no word alone on a last line, description lines padded to the bytes at which the game cuts them."""
    en = even(entry, en)
    name = group(entry)
    if name in ("yesno", "door_yesno") and len(en.split()) == 2:
        first, second = en.split()
        off = 0 if entry["id"] == "EXE.005b74" else 2.5  # the yellow highlight: its middle lies right of the Japanese's
        return aim(aim("", first, "はい", off), second, "いいえ", second_answer(entry) + off)
    if name == "entry_side" or entry["id"] in ("S11.0954", "S11.0970"):  # "OK" in its cursor, "Save" in its frame
        return aim("", en, entry["jp"], 4 if en == "OK" else 0)  # 4: the lower buttons start earlier (nameentry.asm)
    if name == "entry_box" and "%s" in en:  # the English is shorter than the Japanese: to the middle for 5 or 6 letters
        return "\u3000" + en
    if name == "caption":
        widest = max((width(line) for page in pages(en) for line in page), default=0)
        column = max(0, round((23 - widest / font.CELL) / 2))
        return re.sub(r"\[06 0500..00", f"[06 0500{column:02x}00", en, count=1)
    if name in ("skill_desc", "item_desc") and "[n]" in en:
        size = BOX[name].size
        *lines, last = en.split("[n]")
        return "".join(x + " " * (size - len(textfmt.encode(x))) for x in lines) + last
    return en


def entries():
    for path in sorted(textfmt.SCRIPT.rglob("*.json")):
        yield from json.loads(path.read_text(encoding="utf-8"))


def check():
    """boxes.py on every group (row and shot), then the pixel lint on the English."""
    rows, bad = [], []
    for e in entries():
        name = group(e)
        if name is None:
            if e["box"] == "program":
                bad.append(f"{e['id']}: no group in tools/groups.py")
            continue
        if name not in BOX:
            bad.append(f"{e['id']}: group {name} has no size")
            continue
        plain = [textfmt.TOKEN.sub("", x.replace("[nl]", "\\n").replace("[n]", "\\n")).replace("\t", " ")
                 for x in (e["jp"], e.get("en") or "")]
        rows.append("\t".join((e["id"], name, *plain)))
        bad += [f"{e['id']}: {p}" for p in problems(e, e.get("en") or "")]
    out = ROOT / "work" / "boxes" / "TEXT.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} strings in {len({r.split(chr(9))[1] for r in rows})} groups, {len(bad)} pixel problems")
    for line in bad[:40]:
        print(" ", line)
    gate = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "skill.py"), "boxes.py", str(out),
                           str(BOXES), "--root", str(ROOT)], stdin=subprocess.DEVNULL)
    return 1 if bad or gate.returncode else 0


def main(args):
    if args == ["check"]:
        return check()
    if args == ["list"]:
        count = {}
        for e in entries():
            count[group(e)] = count.get(group(e), 0) + 1
        for name, n in sorted(count.items(), key=str):
            print(f"{name or '(not translated)':18s} {n:6d}  {BOX[name] if name in BOX else ''}")
        return 0
    if len(args) == 2 and args[0] == "widest":
        found = [(width(line), e["id"], line) for e in entries() if group(e) == args[1] and e.get("en")
                 for page in pages(e["en"]) for line in page]
        for row in sorted(found, reverse=True)[:20]:
            print(*row)
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
