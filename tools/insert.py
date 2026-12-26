"""Put the English of script/*.json back into the game's files (tools/build.py calls write_all).

- Scenario chunks and the SCP/MAIN scripts that decode whole are rebuilt with every offset moved (tools/reloc.py), so
  a line may have any length; an AV file grows by whole sectors when a chunk needs them.
- SCP/MAIN files with data tables: the save menu (S11) appends longer strings and repoints its u16 table; the staff
  roll (S14) and the test menu (SED) keep their layout, so their strings have a byte limit.
- Program strings: in place when they fit, else moved into the font's rarest kanji, with every reference repointed.
  Names inside the character records keep their field.
"""
import json
import re
import struct
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import font
import groups
import reloc
import scripts
import textfmt
import vm

SECTOR = scripts.SECTOR
BODY_MAX = 0x7000  # opcode 0A builds its strings at body + 0x7000
RELOCATED = ("S01", "S07", "S08", "S09", "S13")  # S07 is over BODY_MAX already: its total may not grow
END = b"\x1b\x00"
# glyphs of the codes 9340..9872: the rarest kanji the font has, free once no Japanese is drawn
POOL = (0x800BEB08, 0x800C33D0)


class Report:
    """What did not fit, as (id, bytes needed, bytes there)."""

    def __init__(self):
        self.long = []

    def add(self, ident, need, room):
        self.long.append((ident, need, room))


def load(script=textfmt.SCRIPT):
    """{id: entry} of every text the player can see."""
    out = {}
    for path in sorted(script.rglob("*.json")):
        for e in json.loads(path.read_text(encoding="utf-8")):
            if e["box"] not in ("debug", "namegrid", "unused", "savekey"):
                out[e["id"]] = e
    return out


def name_cells(text):
    """The argument of opcode 95 (name box width, 2..8 characters): a box of n has 14 + 12n clean pixels, and the name
    starts 11 px from the left edge: keep 4 px free on the right, too."""
    if font.width(text) == font.CELL * len(textfmt.TOKEN.sub("", text)):  # Japanese: as the game does it
        return len(textfmt.TOKEN.sub("", text))
    return min(8, max(2, -((14 - 4 - font.width(text)) // 12)))


def chunk_body(b, ident, texts, main=False):
    """The script body with the texts {id: English} in it, every offset moved."""
    new = {}
    b = bytearray(b)
    for start, _, entry in textfmt.script_entries(b, ident, main):
        if texts.get(entry["id"]):
            new[start] = textfmt.encode(texts[entry["id"]]) + END
            if entry["box"] == "name" and b[start - 11:start - 8] == b"\x95\0\0":  # 95 <mask> n, 0F <mask> 4 <offset>
                b[start - 8] = name_cells(texts[entry["id"]])
    return reloc.rebuild(bytes(b), new)


def av_file(path, texts):
    """The AV file with its chunks rebuilt: (bytes, ids of chunks over the size limit)."""
    buf = path.read_bytes()
    table = list(struct.unpack("<512I", buf[:SECTOR]))
    out = bytearray(buf[:SECTOR])
    over = []
    starts = [(n, table[n], table[n + 1]) for n in range(0, 512, 2)
              if table[n] and table[n] * SECTOR < len(buf) and table[n + 1] > table[n]]
    if not starts:
        return buf, over
    moved = {}  # old sector -> new sector, for both ends of every chunk
    bodies = {i: data for i, _, data, _ in scripts.chunks(path)}
    first = min(s for _, s, _ in starts)
    out += buf[SECTOR:first * SECTOR]
    for k, (n, start, end) in enumerate(starts):
        ident = f"{path.stem}.{n // 2:02x}"
        body = chunk_body(bodies[n // 2][4:], ident, texts)
        if len(body) > BODY_MAX:
            over.append((ident, len(body), BODY_MAX))
            body = body[:BODY_MAX]
        data = bodies[n // 2][:2] + len(body).to_bytes(2, "big") + body
        if body == bodies[n // 2][4:]:
            data = buf[start * SECTOR:end * SECTOR]
        else:
            data += bytes(max((end - start) * SECTOR - len(data), -len(data) % SECTOR))
        moved[start] = len(out) // SECTOR
        out += data
        moved[end] = len(out) // SECTOR
        following = starts[k + 1][1] if k + 1 < len(starts) else len(buf) // SECTOR
        out += buf[end * SECTOR:following * SECTOR]  # the scene's image archive
    for n in range(512):
        if table[n] in moved:
            table[n] = moved[table[n]]
        elif table[n]:
            table[n] += (len(out) - len(buf)) // SECTOR if table[n] * SECTOR >= len(buf) else 0
    out[:SECTOR] = struct.pack("<512I", *table)
    return bytes(out), over


def av_job(texts, path):
    ids = {k: v for k, v in texts.items() if k.startswith(path.stem + ".")}
    return path, (*av_file(path, ids),) if ids else (None, [])


def fixed(b, spans, texts, report):
    """Write each English string over its Japanese, padded: spaces before a 1B 00 (code follows it), else NULs."""
    b = bytearray(b)
    for start, end, entry in spans:
        en = texts.get(entry["id"])
        if not en:
            continue
        code = b[end - 2:end] == END
        room = end - start - 2 * code
        raw = textfmt.encode(en)
        if len(raw) > room:
            report.add(entry["id"], len(raw), room)
            continue
        b[start:start + room] = raw + (b" " if code else b"\0") * (room - len(raw))
    return bytes(b)


def save_menu(b, spans, texts, report):
    """S11: the strings outside the bytecode each have one u16 pointer; a longer one goes to the end of the file."""
    covered = vm.covered(b, vm.disasm(b)[0])
    new = bytearray(b)
    for start, end, entry in spans:
        en = texts.get(entry["id"])
        if not en:
            continue
        raw = textfmt.encode(en)
        room = end - start
        if b[end - 2:end] == END:
            raw += END
        if len(raw) <= room:
            new[start:end] = raw + bytes(room - len(raw))
            continue
        needle = start.to_bytes(2, "little")
        at = [m.start() for m in re.finditer(b"(?=" + re.escape(needle) + b")", b)]
        free = [p for p in at if not covered[p]] or at
        if len(free) != 1:
            report.add(entry["id"], len(raw), room)
            continue
        new += bytes(len(new) % 2)
        new[free[0]:free[0] + 2] = len(new).to_bytes(2, "little")
        new += raw + b"\0"
    return bytes(new)


ROLL = 0x13A  # S14: the stream the staff roll reads; two u16 at 0x136 point into it
ROLL_CARD = (0xDC, 0xDE, 0x126)  # the card before it: the u16 that points at its text, the text, the code behind


COPYRIGHT = "黜"  # the font has the copyright sign in this place


def narrow(text):
    """Full-width Latin letters, digits and spaces as plain ones."""
    return "".join(" " if c == "\u3000" else chr(ord(c) - 0xFEE0) if "！" <= c <= "～" else c for c in text)


def staff_roll(b, spans, texts, report):
    """S14: the lines are read one behind the other (0x800340C0): a NUL string up to the next even offset from its
    start, `0D 00` a blank line, `0E n` the next section, an empty string the end. So the whole stream is written
    again, at the end of the body, and so is the card shown before it."""
    out = bytearray(b)
    ids = {start: entry["id"] for start, _, entry in spans}
    at, text, behind = ROLL_CARD
    if texts.get(ids.get(text)):
        out[at:at + 2] = len(out).to_bytes(2, "little")
        out += textfmt.encode(texts[ids[text]]).replace(b"(C) ", COPYRIGHT.encode("cp932")) + END
        out[text:text + 5] = b"\x2a\x01\x00" + behind.to_bytes(2, "little")  # what 1B 00 returns to: go on there
    out += bytes(len(out) % 2)
    new, moved, p = bytearray(), {}, ROLL
    while b[p]:
        moved[p] = len(out) + len(new)
        if b[p] in (0x0D, 0x0E):
            new += b[p:p + 2]
            p += 2
            continue
        end = p
        while b[end]:
            end += 2
        raw = b[p:end].rstrip(b"\0")
        if texts.get(ids.get(p)):
            raw = textfmt.encode(texts[ids[p]])
        elif texts and not textfmt.JAPANESE.search(raw.decode("cp932").replace(COPYRIGHT, "")):
            raw = narrow(raw.decode("cp932")).encode("cp932")  # names in full-width Latin letters, not in script/
        new += raw + bytes(2 + len(raw) % 2)
        p = end + 2
    for at in (0x136, 0x138):
        out[at:at + 2] = moved[int.from_bytes(b[at:at + 2], "little")].to_bytes(2, "little")
    return bytes(out + new + bytes(2))


def fullwidth(text, room=None):
    """Latin letters and digits as two-byte Shift-JIS, a space as the full-width one, padded to room cells."""
    wide = "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else "\u3000" for c in text)
    return (wide + "\u3000" * (room - len(wide) if room else 0)).encode("cp932")


# The entry screen's pages: 7 rows of 17 cells, in blocks of 5 (asm/nameentry.asm)
NAME_PAGES = (
    ("abcde fghij klmno", "pqrst uvwxy z", "", "01234 56789", "!?.-"),
    ("ABCDE FGHIJ KLMNO", "PQRST UVWXY Z", "", "01234 56789", "!?.-"),
)
DIGIT_PAGES = ((0xE82, 0xED4), (0x1EA, 0x22A))  # the first kanji group: of the name screen, of the password screen
# names the hero may not take: the original's list, as far as 6 letters allow (NUL pair after each, two after all)
NAMES_TAKEN = ("Taiko", "KoHiko", "Hiko", "Dokoso", "Doko", "Tenko", "Shinko", "Dakki", "Daji")
NAMES_AT = 0x25AC


def name_entry(b):
    """S12's body with Latin pages for the two kana pages and digits for the first kanji group."""
    b = bytearray(b)
    for start, rows in zip((0xB12, 0xC00), NAME_PAGES):
        assert b[start:start + 2] in ("あ".encode("cp932"), "ア".encode("cp932")), "name grid moved"
        page = b"".join(fullwidth(row, 17) for row in rows + ("",) * (7 - len(rows)))
        b[start:start + len(page)] = page
    b[0xCEE:0xCF6] = fullwidth("0000")  # the group's label
    for start, end in DIGIT_PAGES:
        assert b[start:start + 6] == "亜唖娃".encode("cp932"), "kanji list moved"
        b[start:end] = fullwidth("0123456789!?.-", (end - start) // 2)
    assert b[NAMES_AT:NAMES_AT + 6] == "太公望".encode("cp932"), "name list moved"
    room = b.index(b"\0\0\0\0", NAMES_AT) + 4 - NAMES_AT
    names = b"".join(fullwidth(n) + b"\0\0" for n in NAMES_TAKEN) + b"\0\0"
    assert len(names) <= room, f"reserved names: {len(names)} bytes, {room} free"
    b[NAMES_AT:NAMES_AT + len(names)] = names
    return bytes(b)


def main_file(path, texts, report):
    d = path.read_bytes()
    size = 4 + int.from_bytes(d[2:4], "big")
    b = d[4:size]
    name = path.stem
    if name in RELOCATED:
        body = chunk_body(b, name, texts, main=True)
    else:
        spans = textfmt.script_entries(b, name, main=True)
        body = {"S11": save_menu, "S14": staff_roll}.get(name, fixed)(b, spans, texts, report)
        if name == "S12":
            body = name_entry(body)
    if len(body) > max(BODY_MAX, len(b)):
        report.add(name, len(body), BODY_MAX)
    return d[:2] + len(body).to_bytes(2, "big") + body + d[size:]


def map_body(b, ident, texts, report):
    """A walkable map with its texts. Its data tables hold offsets nobody mapped, so nothing moves: a text that is too
    long goes to the end of the body, and the instructions that show it point there."""
    seen = textfmt.map_code(b)
    shown = {}  # text offset -> [(position of its u16, the text follows that instruction)]
    for (start, mode), (end, kind, op, _) in seen.items():
        if kind == "op" and mode != "text" and (op in (0x0E, 0x0F) or op in vm.CHOICES):
            try:
                found = reloc.pointers(b, start, mode)
            except reloc.Unknown:  # data the sweep took for code
                continue
            for at, target in found:
                shown.setdefault(target, []).append((at, target == end))
    new = bytearray(b)
    for start, end, entry in textfmt.map_entries(b, ident):
        en = texts.get(entry["id"])
        if not en:
            continue
        raw = textfmt.encode(en)
        if entry["box"] in ("place", "yesno"):  # fixed fields
            room, pad = end - start, "　".encode("cp932") if entry["box"] == "place" else b" "
            if len(raw) > room:
                report.add(entry["id"], len(raw), room)
                continue
            raw += b" " * ((room - len(raw)) % len(pad))
            new[start:end] = raw + pad * ((room - len(raw)) // len(pad))
            continue
        raw += END
        users = shown.get(start, [])
        inline = any(follows for _, follows in users)
        if len(raw) == end - start or len(raw) < end - start and not inline:
            new[start:start + len(raw)] = raw
            continue
        if not users:
            report.add(entry["id"], len(raw), end - start)
            continue
        for at, _ in users:
            new[at:at + 2] = len(new).to_bytes(2, "little")
        if inline:  # the text is now called, and what comes back lands here: go on behind the old text
            new[start:start + 5] = b"\x2a\x01\x00" + end.to_bytes(2, "little")
        new += raw
    return bytes(new)


def map_file(path, texts, report):
    """AMAP.BIN with its maps rebuilt; a map that outgrows its sectors moves the ones behind it."""
    buf = path.read_bytes()
    count = scripts.MAPS + 1
    table = struct.unpack(f"<{count}I", buf[:4 * count])
    out, moved = bytearray(buf[:table[0] * SECTOR]), {table[0]: table[0]}
    for n, at, data, room in scripts.maps(path):
        body = map_body(data[4:], f"AMAP.{n:02x}", texts, report)
        if len(body) > BODY_MAX:
            report.add(f"AMAP.{n:02x}", len(body), BODY_MAX)
        new = data[:2] + len(body).to_bytes(2, "big") + body
        rest = buf[at + len(data):at + room]
        assert not any(rest), f"AMAP.BIN map {n}: data behind the script"
        out += new + bytes(max(room - len(new), -len(new) % SECTOR))
        moved[table[n + 1]] = len(out) // SECTOR
    out[:4 * count] = struct.pack(f"<{count}I", *(moved[s] for s in table))
    return bytes(out)


def references(exe):
    """{address: [(kind, file offset)]}: pointer words, and lui + addiu pairs (offsets of both)."""
    out = {}
    base = textfmt.EXE_BASE
    words = struct.unpack_from(f"<{(len(exe) - 0x800) // 4}I", exe, 0x800)
    code_end = (0xAE000 - 0x800) // 4
    for i, w in enumerate(words):
        if 0x80010000 <= w < 0x800D0000:
            out.setdefault(w, []).append(("word", 0x800 + 4 * i))
        if i >= code_end or w >> 26 != 0x0F:
            continue
        reg, high = w >> 16 & 31, (w & 0xFFFF) << 16
        for j in range(i + 1, min(i + 16, code_end)):
            x = words[j]
            if x >> 26 == 0x09 and x >> 21 & 31 == reg:
                low = x & 0xFFFF
                address = high + (low - 0x10000 if low & 0x8000 else low)
                out.setdefault(address, []).append(("pair", 0x800 + 4 * i, 0x800 + 4 * j))
            elif x >> 26 == 0x0F and x >> 16 & 31 == reg:
                break
    return out


# the save shop's passwords (pointer table 0x800AD564); the entry screen takes 6 letters
PASSWORDS = {f"EXE.{at:06x}" for at in (0x5B84, 0x5B94, 0x5BA0, 0x5BAC, 0x5BB8)}


def program(exe, texts, report, places=None):
    """The program with its strings replaced (before or after the renderer patch: the ranges do not overlap).
    places: a dict that gets {id: address} of every string put in."""
    places = {} if places is None else places
    new = bytearray(exe)
    refs = references(exe)
    base = textfmt.EXE_BASE
    pool, limit = POOL
    skip = textfmt.printf_only(exe)
    for start, end, entry in textfmt.program_entries(textfmt.TREE / textfmt.EXE, "EXE", textfmt.EXE_RANGES, skip):
        en = texts.get(entry["id"])
        if not en or entry["box"] == "debug":
            continue
        # a password is compared with what the entry screen builds: two bytes a letter
        raw = fullwidth(en) if entry["id"] in PASSWORDS and en.isascii() else textfmt.encode(en)
        places[entry["id"]] = base + start
        if entry["box"] == "record":
            room = textfmt.RECORD_NAME - 1
            if len(raw) > room:
                report.add(entry["id"], len(raw), room)
            else:
                new[start:start + room] = raw + bytes(room - len(raw))
            continue
        assert exe[end] == 0, f"{entry['id']} has no NUL"
        room = end - start + 1
        while exe[start + room] == 0 and (start + room) % 4:  # the padding up to the next word
            room += 1
        if len(raw) < room:
            new[start:start + room] = raw + bytes(room - len(raw))
            continue
        found = refs.get(base + start, [])
        if not found or pool + len(raw) + 1 > limit:
            report.add(entry["id"], len(raw), room - 1)
            continue
        new[pool - base:pool - base + len(raw) + 1] = raw + b"\0"
        places[entry["id"]] = pool
        for kind, at, *second in found:
            if kind == "word":
                struct.pack_into("<I", new, at, pool)
            else:
                struct.pack_into("<H", new, at, (pool + 0x8000) >> 16)
                struct.pack_into("<H", new, second[0], pool & 0xFFFF)
        pool += -(-(len(raw) + 1) // 4) * 4
    return bytes(new), pool - POOL[0]


OVERLAY_BASE = 0x80134480
YZ_RENDERER, YZ_TEXT = 0x80149FB0, 0x800BE000  # the panel game's rules renderer and ours (asm/miniyz.asm)


def overlay(path, texts, report):
    name = path.stem
    b = path.read_bytes()
    spans = textfmt.program_entries(path, name, textfmt.OVERLAYS[name], logs_end=True)
    b = bytearray(fixed(b, spans, texts, report))
    if name == "MINIYZ":
        at = YZ_RENDERER - OVERLAY_BASE
        assert b[at:at + 4] == bytes.fromhex("d8ffbd27"), "MINIYZ renderer moved"
        b[at:at + 8] = struct.pack("<II", 2 << 26 | (YZ_TEXT & 0x0FFFFFFF) >> 2, 0)  # j; nop
    return bytes(b)


def write_all(out, texts, exe):
    """Write every file that changes into out (same relative paths as the disc). exe = the patched program's bytes.
    Returns (changed relative paths, report, bytes used of the string pool)."""
    report = Report()
    done = {}
    entries = load()
    texts = {k: groups.layout(entries[k], v) for k, v in texts.items()}
    with ProcessPoolExecutor(8) as pool:
        for path, (data, over) in pool.map(partial(av_job, texts), scripts.files(textfmt.TREE)):
            for item in over:
                report.add(*item)
            if data is not None:
                done[path.relative_to(textfmt.TREE)] = data
    for path in sorted((textfmt.TREE / "SCP" / "MAIN").glob("S*.BIN")):
        if path.stem == "S12" or any(k.startswith(path.stem + ".") for k in texts):
            done[path.relative_to(textfmt.TREE)] = main_file(path, texts, report)
    if any(k.startswith("AMAP.") for k in texts):
        done[textfmt.MAPS] = map_file(textfmt.TREE / textfmt.MAPS, texts, report)
    for name in textfmt.OVERLAYS:
        path = textfmt.TREE / name / f"{name}.BIN"
        if any(k.startswith(name + ".") for k in texts):
            done[path.relative_to(textfmt.TREE)] = overlay(path, texts, report)
    exe, used = program(exe, texts, report)
    done[(textfmt.TREE / textfmt.EXE).relative_to(textfmt.TREE)] = exe
    for rel, data in done.items():
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return sorted(done), report, used
