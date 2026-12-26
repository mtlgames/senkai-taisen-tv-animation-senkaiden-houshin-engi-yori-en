"""The game's text as script/*.json, and back to bytes.

    python -X utf8 tools/textfmt.py dump     write script/ from work/tree (keeps the English already there)
    python -X utf8 tools/textfmt.py stats    entry and character counts per box

jp holds the Shift-JIS text; codes are written in brackets:
    [nl]          1B 0D, a new line in a script text
    [XX aabb..]   1B XX and its argument bytes (docs/re/text.md lists them)
    [n] [\\m]      a newline byte, and a backslash code (\\m, \\0, \\1) in program and table strings
    [x8790]       bytes cp932 would not give back
A script entry ends before its 1B 00, a table or program string before its NUL."""
import json
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import scripts
import vm

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work" / "tree"
SCRIPT = ROOT / "script"
EXE = "SLPS_027.36"
EXE_BASE = 0x8000F800  # address of file offset 0
PRINTF = 0x80081524
# where the program keeps its strings (file offsets): constants, character records, short names
EXE_RANGES = ((0x800, 0x8A00), (0x84240, 0x86240), (0xBF2C0, 0xBFA00))
RECORDS = EXE_RANGES[1]  # character records: stride 0x40, number, class, then the name in 12 bytes with its NUL
RECORD_SIZE, RECORD_NAME = 0x40, 12
LEVEL = 0xBF660  # "Ｌｖ．": the one label in full-width letters only, which the search for Japanese passes over
OVERLAYS = {  # where each minigame overlay keeps its strings (file offsets); elsewhere is code, TIM and sound data
    "MINIHK": ((0x10E00, 0x11720),),
    "MINIKT": ((0x2C0, 0x490), (0x23A0, 0x23C0)),
    "MINISP": ((0x150, 0x210),),
    "MINIYZ": ((0x2C0, 0x400), (0xC40, 0xC90), (0x19C0, 0x1A80), (0x2340, 0x23C0)),
}
TABLE_FILES = ("S11", "S12", "S14")  # SCP/MAIN files with strings outside the bytecode
# SED boots the game and opens its test menu only with a debug flag; nothing else reaches S01 and S09 (window test)
TEST_MENUS = ("SED", "S01", "S09")
# Parts of the memory-card title, which the load menu reads back by position: they stay Japanese, or old saves and the
# game's own list break (docs/re/text.md, "Save titles"). Place names, chapter numbers, hero names, the format.
SAVE_KEYS = {f"EXE.{at:06x}" for at in (
    0x6264, 0x6280, 0x629C, 0x62AC, 0x62BC, 0x62D8, 0x62F4, 0x6304, 0x6314, 0x6324, 0x6334, 0x6350, 0x6360, 0x6370,
    0x6380, *range(0x67B0, 0x6850), 0xBF994, 0xBF998, 0xBF99C, 0xBF9A0, 0xBF9A4, 0xBF9A8, 0xBF9AC)}
# Developer text the log rules miss: only printf shows it, or nothing refers to it
LOGS = {"EXE.0064d4", "EXE.0068fc", "EXE.007fdc", "EXE.0bf98c", "MINIHK.010e48", "MINIHK.0116d0", "MINIHK.0116fc",
        "MINIYZ.0002d4", "MINIYZ.0002f8", "MINIYZ.0019d4", "MINIYZ.00235c"}
MAPS = Path("SCP/MAIN/AMAP.BIN")  # the walkable maps (scripts.maps)
# a place on a map: a record of 60 bytes, 26 of them the name, padded with full-width spaces, before its x and y
PLACE = re.compile(rb"(?<=\x00)(?:[\x81-\x9f\xe0-\xfc][\x40-\x7e\x80-\xfc]){13}(?=[\x00-\xff][\x00\x80])")
JAPANESE = re.compile("[぀-ヿ㐀-鿿々]")
TOKEN = re.compile(r"\[[^\]\n]*\]")
LOG = re.compile(r"[A-Za-z]{3,}|=%d|%d[,:]")


def ibm_codes():
    """Characters the game writes with the IBM extension codes (FAxx-FCxx, e.g. 汜 = FAF6), where Python's cp932
    would pick the NEC copy of the same character."""
    out = {}
    for lead in (0xFA, 0xFB, 0xFC):
        for trail in range(0x40, 0xFD):
            raw = bytes((lead, trail))
            try:
                c = raw.decode("cp932")
            except UnicodeError:
                continue
            if c.encode("cp932")[0] in (0xED, 0xEE):
                out[c] = raw
    return out


HEART = "鶚"  # its glyph in this game's font is a heart; English writes ♥
IBM = ibm_codes() | {"♥": HEART.encode("cp932")}


def to_bytes(text):
    return b"".join(IBM.get(c) or c.encode("cp932") for c in text)


def char(raw):
    try:
        c = raw.decode("cp932")
        if to_bytes(c) == raw and c not in "[]" and c >= " ":
            return c
    except UnicodeError:
        pass
    return f"[x{raw.hex()}]"


def encode(text):
    out = bytearray()
    pos = 0
    for m in list(TOKEN.finditer(text)) + [None]:
        out += to_bytes(text[pos:m.start() if m else len(text)])
        if not m:
            return bytes(out)
        body = m.group()[1:-1]
        if body == "nl":
            out += b"\x1b\x0d"
        elif body == "n":
            out += b"\n"
        elif body.startswith("\\"):
            out += to_bytes(body)
        elif body.startswith("x"):
            out += bytes.fromhex(body[1:])
        else:
            out += b"\x1b" + bytes.fromhex(body)
        pos = m.end()


# ---- script bytecode: SCP chunks and SCP/MAIN ----

def runs(b, seen):
    """[(start, end, [(offset, item)])]: each stretch of text mode up to and including its 1B 00."""
    out, items, end = [], [], None
    for offset, item in sorted((s, v) for (s, mode), v in seen.items() if mode == "text"):
        if items and offset != end:
            out.append((items[0][0], end, items))
            items = []
        items.append((offset, item))
        end = item[0]
        if item[1] == "op" and item[2] == 0x00:
            out.append((items[0][0], end, items))
            items = []
    if items:
        out.append((items[0][0], end, items))
    return out


def dialogue(b, items):
    """A real text run (the SCP/MAIN data tables also decode as runs): only dialogue codes, only real characters."""
    last = items[-1][1]
    if not (last[1] == "op" and last[2] == 0x00):
        return False
    for offset, (end, kind, op, _) in items:
        if kind == "op":
            if op not in vm.TEXT_OPS:
                return False
        else:
            raw = b[offset:end]
            if len(raw) == 1 and not 0x20 <= raw[0] <= 0x7E:
                return False
            try:
                raw.decode("cp932")
            except UnicodeError:
                return False
    return True


def run_text(b, items):
    """(jp, characters) of a run without its final 1B 00."""
    parts, chars = [], 0
    for offset, (end, kind, op, _) in items[:-1]:
        if kind == "char":
            parts.append(char(b[offset:end]))
            chars += 1
        elif op == 0x0D and end == offset + 2:
            parts.append("[nl]")
        else:
            args = b[offset + 2:end].hex()
            parts.append(f"[{op:02x} {args}]" if args else f"[{op:02x}]")
    return "".join(parts), chars


def boxes(b, seen):
    """{text offset: box name} from the instructions that point at text."""
    out = {}
    for (start, mode), (end, kind, op, args) in seen.items():
        if kind != "op":
            continue
        if op in (0x0E, 0x0F):
            window = args[0][1]
            out[args[1][1]] = "say" if (op, window) == (0x0F, 1) else "name" if window == 4 else f"win{op:02x}_{window}"
        elif op in vm.CHOICES or op == 0x97:
            # read the entries again: decode() only returns where they point
            for target, what in vm.decode(b, start + (2 if mode == "text" else 1), op)[1]:
                if what == "text":  # the last argument is the look: 1 = lines in the dialogue box, others = small plaques
                    out[target] = "plaque" if op in vm.CHOICES and args[-1][1] != 1 else "choice"
    return out


def data_strings(b, taken, lo=0, hi=None, least=1):
    """(start, end, jp) of the NUL-terminated strings with `least` Japanese characters in b[lo:hi] outside the taken
    spans."""
    hi = len(b) if hi is None else hi
    one = rb"(?:[\x81-\x9f\xe0-\xfc][\x40-\x7e\x80-\xfc]|[\x20-\x7e]|\n|\x1c)"  # 1C follows one save-screen word
    for m in re.finditer(one + rb"+(?=\x00)", b[lo:hi]):
        start, end = lo + m.start(), lo + m.end()
        if any(taken[start:end]):
            continue
        raw = m.group()
        parts, p, bad = [], 0, False
        while p < len(raw):
            if raw[p] == 0x5C and p + 1 < len(raw) and 0x21 <= raw[p + 1] <= 0x7E and raw[p + 1] not in b"[]":
                parts.append(f"[\\{chr(raw[p + 1])}]")
                p += 2
                continue
            if raw[p] == 0x0A:
                parts.append("[n]")
                p += 1
                continue
            size = vm.char_size(raw[p])
            parts.append(char(raw[p:p + size]))
            bad |= parts[-1].startswith("[x") and raw[p] != 0x1C
            p += size
        jp = "".join(parts)
        plain = TOKEN.sub("", jp)
        if len(JAPANESE.findall(plain)) >= least and not bad:
            yield start, end, jp


@lru_cache(maxsize=None)  # the sweep takes half a second, and each map is read several times
def map_code(b):
    """vm.disasm for a map: the sweep also reads data as code there, so it may only add to what the entry reaches."""
    sure = {}
    vm.walk(b, sure, 0)
    mark = vm.covered(b, sure)
    return {k: v for k, v in vm.disasm(b)[0].items() if k in sure or not any(mark[k[0]:v[0]])}


def map_entries(b, ident):
    """Entries of one walkable map: its script's texts, the yes/no line of opcode B8 and the names of its places."""
    seen = map_code(b)
    out = script_entries(b, ident, main=True, seen=seen)
    for (start, mode), (end, kind, op, args) in seen.items():
        if kind == "op" and op == 0xB8 and mode != "text":  # B8 table, number, column, row, centred
            at = vm.u16(b, args[0][1] + 2 * args[1][1])
            out.append((at, b.index(b"\0", at), {"id": f"{ident}.{at:04x}", "box": "yesno"}))
    out += [(*m.span(), {"id": f"{ident}.{m.start():04x}", "box": "place"}) for m in PLACE.finditer(b)]
    for start, end, entry in out:
        entry.setdefault("jp", "".join(char(b[p:p + 2]) for p in range(start, end, 2)))
    return sorted(out, key=lambda e: e[0])


def script_entries(b, ident, main=False, seen=None):
    """Entries of one script body b (from its base), each with its byte span."""
    seen = seen or vm.disasm(b)[0]
    where = boxes(b, seen)
    taken = bytearray(len(b))
    out, speaker = [], ""
    for start, end, items in runs(b, seen):
        if main and not dialogue(b, items):
            continue
        jp, chars = run_text(b, items)
        if not chars:
            continue
        taken[start:end] = b"\x01" * (end - start)
        entry = {"id": f"{ident}.{start:04x}", "box": "debug" if ident in TEST_MENUS else where.get(start, "unused")}
        if entry["box"] == "name":
            speaker = TOKEN.sub("", jp)
        elif entry["box"] == "say" and speaker:
            entry["speaker"] = speaker
        entry["jp"] = jp
        out.append((start, end, entry))
    if main and ident in TABLE_FILES:  # NUL strings among the script's tables: menus, name entry, staff roll
        for start, end, jp in data_strings(b, taken, least=2):  # one character alone is table bytes
            box = "namegrid" if ident == "S12" else "table"  # S12's strings are the name-entry character sets
            out.append((start, end, {"id": f"{ident}.{start:04x}", "box": box, "jp": jp}))
    return sorted(out, key=lambda e: e[0])


# ---- program strings ----

def printf_only(exe):
    """Addresses of strings the program only hands to printf (development logs nobody sees)."""
    words = struct.unpack_from(f"<{(0xAE000 - 0x800) // 4}I", exe, 0x800)
    uses = {}
    for i, w in enumerate(words):
        if w >> 26 != 0x0F:  # lui
            continue
        reg, high = (w >> 16) & 31, (w & 0xFFFF) << 16
        for j in range(i + 1, min(i + 8, len(words))):
            x = words[j]
            if x >> 26 in (0x09, 0x0D) and (x >> 21) & 31 == reg:  # addiu, ori
                low = x & 0xFFFF
                address = high + (low - 0x10000 if x >> 26 == 0x09 and low & 0x8000 else low)
                calls = [c for c in words[max(i, j - 1):j + 4] if c >> 26 == 0x03]
                uses.setdefault(address, set()).add(0x80000000 | (calls[0] & 0x3FFFFFF) << 2 if calls else 0)
                break
    pointed = {w for w in words if 0x80010000 <= w < 0x800CE000}
    pointed |= {struct.unpack_from("<I", exe, p)[0] for p in range(0xAE000, len(exe) - 3, 4)}
    return {a for a, calls in uses.items() if calls == {PRINTF} and a not in pointed}


def program_entries(path, ident, ranges, skip=frozenset(), logs_end=False):
    """logs_end: the overlays' developer messages end with a newline, their on-screen text does not."""
    b = path.read_bytes()
    taken = bytearray(len(b))
    out = []
    for lo, hi in ranges:
        if (lo, hi) == RECORDS:
            for start in range(lo + 2, hi, RECORD_SIZE):
                end = b.index(b"\0", start)
                if end > start:
                    jp = "".join(char(b[p:p + 2]) for p in range(start, end, 2))
                    out.append((start, end, {"id": f"{ident}.{start:06x}", "box": "record", "jp": jp}))
            continue
        found = data_strings(b, taken, lo=lo, hi=hi)
        if ident == "EXE" and lo <= LEVEL < hi:
            end = b.index(b"\0", LEVEL)
            found = sorted([*found, (LEVEL, end, b[LEVEL:end].decode("cp932"))])
        for start, end, jp in found:
            # a log: only ever printed, or written like one (identifiers and name=value, which game text never has)
            log = EXE_BASE + start in skip or LOG.search(TOKEN.sub("", jp)) or (logs_end and jp.endswith("[n]"))
            name = f"{ident}.{start:06x}"
            box = "savekey" if name in SAVE_KEYS else "debug" if log or name in LOGS else "program"
            out.append((start, end, {"id": name, "box": box, "jp": jp}))
    return out


# ---- all sources ----

def scenario(f):
    parts = [(f"{f.stem}.{i:02x}", data[4:]) for i, _, data, _ in scripts.chunks(f)]
    return f"AV/{f.stem}.json", [(n, b, script_entries(b, n)) for n, b in parts]


def sources(tree=TREE):
    """(output file under script/, [(name, buffer, spans)]) where spans is [(start, end, entry)] within buffer."""
    with ProcessPoolExecutor(8) as pool:  # half a minute of disassembly on one core
        yield from pool.map(scenario, scripts.files(tree))
    for f in sorted((tree / "SCP" / "MAIN").glob("S*.BIN")):
        d = f.read_bytes()
        b = d[4:4 + int.from_bytes(d[2:4], "big")]
        yield f"MAIN/{f.stem}.json", [(f.stem, b, script_entries(b, f.stem, main=True))]
    names, bodies = zip(*((f"AMAP.{n:02x}", data[4:]) for n, _, data, _ in scripts.maps(tree / MAPS)))
    with ProcessPoolExecutor(8) as pool:
        yield "MAIN/AMAP.json", list(zip(names, bodies, pool.map(map_entries, bodies, names)))
    exe = (tree / EXE).read_bytes()
    yield "EXE.json", [("EXE", exe, program_entries(tree / EXE, "EXE", EXE_RANGES, printf_only(exe)))]
    for name, ranges in OVERLAYS.items():
        path = tree / name / f"{name}.BIN"
        yield f"OVL/{name}.json", [(name, path.read_bytes(), program_entries(path, name, ranges, logs_end=True))]


def dump(out=SCRIPT, tree=TREE):
    done = {}
    for path in out.rglob("*.json"):
        for e in json.loads(path.read_text(encoding="utf-8")):
            if e.get("en"):
                done[e["id"]] = (e["jp"], e["en"])
    total = 0
    for rel, parts in sources(tree):
        entries = [dict(e, en="") for _, _, spans in parts for _, _, e in spans]
        if not entries:
            continue
        for e in entries:
            old = done.pop(e["id"], None)
            if old:
                if old[0] != e["jp"]:
                    sys.exit(f"{e['id']}: the Japanese changed under existing English; fix by hand")
                e["en"] = old[1]
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        total += len(entries)
    if done:
        sys.exit(f"{len(done)} translated ids are no longer extracted, e.g. {next(iter(done))}")
    return total


def stats(out=SCRIPT):
    rows = {}
    for path in out.rglob("*.json"):
        for e in json.loads(path.read_text(encoding="utf-8")):
            plain = TOKEN.sub("", e["jp"])
            r = rows.setdefault(e["box"], [0, 0, 0])
            r[0] += 1
            r[1] += len(plain)
            r[2] = max(r[2], max((len(x) for x in TOKEN.sub("", e["jp"].replace("[nl]", "\n")).split("\n")), default=0))
    for box, (n, chars, widest) in sorted(rows.items()):
        print(f"{box:10s} {n:6d} entries {chars:8d} chars, widest line {widest}")


if __name__ == "__main__":
    if sys.argv[1:] == ["dump"]:
        print(dump(), "entries")
    elif sys.argv[1:] == ["stats"]:
        stats()
    else:
        sys.exit(__doc__)
