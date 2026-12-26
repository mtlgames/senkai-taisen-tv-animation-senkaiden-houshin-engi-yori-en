"""Marker texts for test builds: every string shows its own id, so a shot names the line it shows.

    marker   the id, then filler to about the Japanese length; codes and line breaks stay where they were
    stress   twice the Japanese bytes (buffers sized for the Japanese show up as damage)
    wide     like marker, but short program strings are rulers, 22 characters long: a shot shows where a field ends

A string too short for its id gets a two-character code: tools/marker.py code CODE finds the entry again.

    python -X utf8 tools/marker.py code 3f        the entries with that code
"""
import re
import sys

import groups
import insert
import textfmt

FILL = "The quick brown fox jumps over the lazy dog, then naps; "
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
CODE = re.compile(r"(\[[^\]\n]*\]|%[-0-9.]*[a-z])")


def short(number):
    return DIGITS[number // 62 % 62] + DIGITS[number % 62]


def text(entry, number, factor=1.0):
    """The marker for one entry: codes and printf fields kept in order, the text between them replaced."""
    parts = CODE.split(entry["jp"])
    sizes = [len(textfmt.encode(p)) if i % 2 == 0 else 0 for i, p in enumerate(parts)]
    ident = entry["id"].split("_")[-1] if entry["id"].startswith("AV") else entry["id"]
    ident = f"#{ident} "
    out, named = [], False
    for i, part in enumerate(parts):
        if i % 2:
            out.append(part)
            continue
        size = int(sizes[i] * factor)
        if not part.strip("　 "):
            out.append(part)
            continue
        head = ""
        if not named:
            named = True
            head = ident if size >= len(ident) else f"{short(number)}"
        body = head + FILL * (size // len(FILL) + 1)
        out.append(body[:max(size, len(head))].rstrip() or ".")
    return "".join(out)


def ruler(entry, number):
    """Two characters of code, then digits: the last digit drawn whole tells the width of the field."""
    return (short(number) + "01234567890123456789")[:11 if entry["box"] == "record" else 22]


def texts(kind):
    factor = {"marker": 1.0, "wide": 1.0, "stress": 2.0}[kind]
    out = {}
    for n, (ident, entry) in enumerate(insert.load().items()):
        if kind == "wide" and entry["box"] in ("program", "record") and len(entry["jp"]) <= 8:
            out[ident] = ruler(entry, n)
            continue
        if entry["box"] == "yesno":
            out[ident] = f"{short(n)}yes No"  # three letters more, or its padding outgrows the field
            continue
        if kind == "marker" and groups.group(entry) in ("skill_desc", "item_desc"):  # the build pads these lines
            head = [f"#{ident[4:]}", short(n) + " second", "third"]
            out[ident] = "[n]".join(head[:groups.BOX[groups.group(entry)].lines])
            continue
        if entry["box"] == "place":  # a sign fits 21 bytes, no id: a code, then 8 to 20 characters
            out[ident] = f"{short(n)} {FILL}"[:8 + n % 13].rstrip()
            continue
        # the staff roll, records and minigames have a fixed layout; S07 may not grow
        rigid = ident.startswith(("S14", "S07", "MINI")) or entry["box"] == "record"
        out[ident] = text(entry, n, 1.0 if rigid else factor)
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["code"] and len(sys.argv) == 3:
        for n, (ident, entry) in enumerate(insert.load().items()):
            if short(n) == sys.argv[2]:
                print(ident, entry["box"], entry["jp"][:60])
    else:
        sys.exit(__doc__)
