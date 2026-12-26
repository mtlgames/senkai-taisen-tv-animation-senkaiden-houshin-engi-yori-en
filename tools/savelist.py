"""The names asm/savelist.asm shows in the save list, as work/gen/save_places.bin and save_heroes.bin.

The memory card title stays Japanese (the menu reads it back by position), so each table maps the bytes the title
holds to the English of the row: a place is 12 bytes of title and 16 of name, a hero 8 and 8. The keys are read from
the game's own tables, place rows 0x800C4A10 (8 bytes a row) and hero rows 0x800C4CD8 (12: title name, chapter
numeral, second spelling).
"""
import struct

EXE_BASE = 0x8000F800
PLACES, HEROES = 0x800C4A10, 0x800C4CD8
PLACE_NAMES = {0: "", 1: "Choka", 2: "Kyo Village", 3: "Chinto Pass", 4: "Rindo Pass", 5: "Kaihai Pass",
               6: "Rakan Village", 7: "Suiren Village", 8: "Senun Pass", 9: "Menchi Castle", 10: "Shisui Pass",
               11: "Seiki", 14: "Suiren Village", 15: "Suiren Village", 18: "Kuryu River", 19: "Kuryu River",
               20: "Kuryu River", 21: "Kingo Island 1", 22: "Kingo Island 2", 23: "Kingo Island 3"}
HERO_NAMES = ["???", "Taikobo", "Yozen", "Nataku", "Hiko Ko", "Sosho", "United", "Senkai"]


def word(exe, address):
    return struct.unpack_from("<I", exe, address - EXE_BASE)[0]


def key(exe, pointer, size):
    at = pointer - EXE_BASE
    raw = exe[at:exe.index(0, at)]
    assert len(raw) <= size, raw
    return raw.ljust(size, b"\0")


def field(name, size):
    assert len(name) < size, name
    return name.encode("ascii").ljust(size, b"\0")


def write(out, exe):
    places = b"".join(key(exe, word(exe, PLACES + 8 * row), 12) + field(name, 16) for row, name in PLACE_NAMES.items())
    heroes = b"".join(key(exe, word(exe, HEROES + 12 * row + column), 8) + field(name, 8)
                      for row, name in enumerate(HERO_NAMES) for column in (0, 8))
    out.mkdir(parents=True, exist_ok=True)
    (out / "save_places.bin").write_bytes(places + bytes(4))
    (out / "save_heroes.bin").write_bytes(heroes + bytes(4))
