"""The movie subtitles for asm/subs.asm, from docs/re/movies.tsv: work/gen/subs.bin.

u16 offsets[52], one per row of the game's movie table (0x800C40A4), then per movie its cues:
u16 first frame, u16 frame after the last, u8 band (0 above the picture, 1 below), u8 lines, the lines as NUL strings,
padded to an even length; u16 0xFFFF ends a movie. 0x80 is the heart, 0x81 the star (asm/subs.asm has the glyphs).
"""
import struct
import textwrap
from pathlib import Path

import font
import groups
import movies

ROOT = Path(__file__).resolve().parents[1]
TABLE, ENTRY, MOVIES = 0x800C40A4, 32, 52
EXE_BASE = 0x8000F800
FPS = 15  # STR frames a second: 10 sectors each at double speed
SYMBOLS = {"♥": b"\x80", "★": b"\x81"}


def names(exe):
    """The movie of each table row, as movies.tsv names it (STR/B/01)."""
    out = []
    for n in range(MOVIES):
        pointer = struct.unpack_from("<I", exe, TABLE - EXE_BASE + ENTRY * n)[0] - EXE_BASE
        path = exe[pointer:exe.index(0, pointer)].decode("ascii")
        out.append(path.split(".")[0].strip("\\").replace("\\", "/"))
    return out


def encode(line):
    assert font.width(line) <= 312, f"subtitle too wide: {line!r}"
    for char, code in SYMBOLS.items():
        line = line.replace(char, code.decode("latin-1"))
    return line.encode("latin-1") + b"\0"


def cue(row):
    lines = groups.pull_down(textwrap.wrap(row["en"], movies.LINE), lambda line, n: len(line) <= movies.LINE)
    assert 1 <= len(lines) <= movies.LINES, f"{row['id']}: {len(lines)} lines"
    out = struct.pack("<HHBB", int(float(row["from"]) * FPS) + 1, int(float(row["to"]) * FPS) + 1,
                      row["kind"] != "card", len(lines)) + b"".join(map(encode, lines))
    return out + bytes(len(out) % 2)


def blob(exe):
    by_movie = {}
    rows = movies.cues()
    for row in rows:
        if row["kind"] == "card" and any(
                v["kind"] == "speech" and (v["file"], v["en"]) == (row["file"], row["en"])
                and float(v["from"]) < float(row["to"]) and float(row["from"]) < float(v["to"]) for v in rows):
            continue  # STR/B/15: a card and the voice say the same words at the same time
        if row["kind"] in ("speech", "song", "card"):
            by_movie.setdefault(row["file"], []).append(cue(row))
    movie_names = names(exe)
    assert set(by_movie) <= set(movie_names), set(by_movie) - set(movie_names)
    head, body, done = [], bytearray(), {}
    for name in movie_names:
        if name not in done:
            done[name] = 2 * MOVIES + len(body)
            body += b"".join(by_movie.get(name, [])) + b"\xff\xff"
        head.append(done[name])
    return struct.pack(f"<{MOVIES}H", *head) + bytes(body)


def write(out, exe):
    out.mkdir(parents=True, exist_ok=True)
    (out / "subs.bin").write_bytes(blob(exe))
