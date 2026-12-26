"""Edit a game-written memory card save (layout in docs/re/debug.md) and fix its checksum.

    python -X utf8 tools/debug/save.py list CARD.mcd [--slot 1]
    python -X utf8 tools/debug/save.py edit CARD.mcd OUT.mcd [--slot 1] [--var N=V].. [--u32 OFFSET=V]..

--var sets script variable N (u32 table at 0x80102E70, saved from data offset 0; variable 0 is the checksum word).
--u32 writes at a data offset (0x1000..0x17FC: the blocks after the variables).
Make a base card first:
    python -X utf8 tools/skill.py emu.py ROM --out work/qa/save --script tools/debug/warp.lua --debugger \
        --var "SCENE='main_11'" --mash 150 --mash-key circle --frames 12000
    copy work/qa/save/memcard1.mcd work/saves/base.mcd
"""
import argparse
import struct
import sys

BLOCK, FRAME, DATA, SIZE = 8192, 128, 0x200, 0x1800
NAME = b"BISLPS-02736-SENKAI"


def find(card, slot):
    """Byte offset of the save data of in-game slot `slot` (its directory entry names it SENKAI<slot>)."""
    for block in range(1, 16):
        entry = card[block * FRAME:(block + 1) * FRAME]
        if entry[0] == 0x51 and entry[10:32].rstrip(b"\0") == NAME + str(slot).encode():
            return block * BLOCK + DATA
    raise SystemExit(f"no save for slot {slot} on this card")


def checksum(data):
    return sum(struct.unpack(f"<{SIZE // 4}I", data)[1:]) & 0xFFFFFFFF


def pairs(items):
    return [tuple(int(x, 0) for x in item.split("=", 1)) for item in items or []]


def edit(card, slot, variables=(), words=()):
    card = bytearray(card)
    at = find(card, slot)
    data = card[at:at + SIZE]
    if struct.unpack_from("<I", data)[0] != checksum(data):
        raise SystemExit("bad checksum in the base save")
    for number, value in variables:
        if not 0 < number < 0x400:
            raise SystemExit(f"variable {number} out of range 1..1023")
        struct.pack_into("<I", data, number * 4, value)
    for offset, value in words:
        if not (4 <= offset <= SIZE - 4 and offset % 4 == 0):
            raise SystemExit(f"bad data offset {offset:#x}")
        struct.pack_into("<I", data, offset, value)
    struct.pack_into("<I", data, 0, checksum(data))
    card[at:at + SIZE] = data
    return bytes(card)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["list", "edit"])
    ap.add_argument("card")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--slot", type=int, default=1)
    ap.add_argument("--var", action="append")
    ap.add_argument("--u32", action="append")
    a = ap.parse_args(argv)
    card = open(a.card, "rb").read()
    if a.cmd == "list":
        at = find(card, a.slot)
        print("title:", card[at - DATA + 4:at - DATA + 68].split(b"\0")[0].decode("cp932"))
        for i, v in enumerate(struct.unpack_from("<1024I", card, at)):
            if i and v:
                print(f"var {i} = {v} ({v:#x})")
        return 0
    if not a.out:
        ap.error("edit needs OUT")
    with open(a.out, "wb") as f:
        f.write(edit(card, a.slot, pairs(a.var), pairs(a.u32)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
