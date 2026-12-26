"""Line and page breaks for English written as a paragraph (tools/batches.py applies it to batches and fixes).

flow(entry, en) returns the text as the box shows it: lines cut at the box's pixels and bytes (tools/groups.py), and in
dialogue more pages when it runs over, a new page starting with a sentence where one fits. Breaks that are already
there stay when the text fits with them; dialogue that does not is joined and cut again. What still does not fit comes
back too long, and the width gate names it.
"""
import re

import groups
import textfmt

PAGE = "[01][04]"  # wait for the button, clear the box
PAGED = ("say", "window2")
KEPT = ("skill_desc", "item_desc", "staff_roll")  # a break here separates fields: never joined
ONE_LINE = {name for name, box in groups.BOX.items() if box.lines == 1}
SENTENCE = re.compile(r'(?<=[.!?~♥]) +|(?<=[.!?~♥]["\')]) +')
STUB = 6


def newline(entry):
    return "[n]" if entry["box"] == "program" else "[nl]"


def words(text):
    """Split at spaces, not inside a code like [0a 0100050000]."""
    glued = textfmt.TOKEN.sub(lambda m: m[0].replace(" ", "\0"), text)
    return [w.replace("\0", " ") for w in glued.split()]


def fits(line, box, row):
    room = box.last if box.last and row == box.lines - 1 else box.px
    return groups.width(line) <= room and not (box.size and len(textfmt.encode(line)) > box.size)


def cut(text, box, row=0):
    """Lines of one paragraph; row is the box row the first of them stands in."""
    out = [""]
    for word in words(text):
        longer = f"{out[-1]} {word}" if out[-1] else word
        if out[-1] and not fits(longer, box, (row + len(out) - 1) % box.lines):
            out.append(word)
        else:
            out[-1] = longer
    if len(out) > 1 and len(textfmt.TOKEN.sub("", out[-1])) < STUB:  # no orphaned word on the last line
        head, _, tail = out[-2].rpartition(" ")
        moved = f"{tail} {out[-1]}"
        if head and "[" not in tail and fits(moved, box, (row + len(out) - 1) % box.lines):
            out[-2:] = [head, moved]
    return out


def paginate(text, box):
    """Pages of lines: whole sentences together where they fit."""
    pages, page = [], ""
    for sentence in SENTENCE.split(text):
        longer = f"{page} {sentence}" if page else sentence
        if len(cut(longer, box)) <= box.lines:
            page = longer
            continue
        if page:
            pages.append(cut(page, box))
        rows = cut(sentence, box)
        while len(rows) > box.lines:
            pages.append(rows[:box.lines])
            rows = cut(" ".join(rows[box.lines:]), box)
        page = " ".join(rows)
    return pages + [cut(page, box)]


def flow(entry, en):
    name = groups.group(entry)
    if name is None or name in ONE_LINE or not en.strip() or not groups.problems(entry, en):
        return en
    box, nl = groups.BOX[name], newline(entry)
    lines = [row for n, line in enumerate(en.split(nl)) for row in (cut(line, box, n) if line.strip() else [line])]
    kept = nl.join(lines)
    if PAGE not in en and not groups.problems(entry, kept) or name in KEPT:
        return kept
    if name not in PAGED:
        joined = nl.join(cut(en.replace(nl, " "), box))
        return kept if groups.problems(entry, joined) else joined
    pages = [p for part in en.split(PAGE) for p in paginate(part.replace(nl, " ").strip(), box)]
    return PAGE.join(nl.join(p) for p in pages)
