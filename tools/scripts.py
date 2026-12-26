"""The script chunks in SCP/1..9/AV*.BIN (layout in docs/re/text.md)."""
import struct
from pathlib import Path

SECTOR = 2048


def chunks(path):
    """Yield (index, byte_offset, script_bytes, room) for every script chunk of one AV file. script_bytes is the
    4-byte header plus the body: the big-endian u16 at offset 2 is the body length, without the header."""
    buf = Path(path).read_bytes()
    table = struct.unpack("<512I", buf[:SECTOR])
    total = len(buf) // SECTOR
    for n in range(0, 512, 2):
        start, end = table[n], table[n + 1]
        if start == 0 or start >= total:
            break
        if end <= start:  # empty slot
            continue
        data = buf[start * SECTOR:end * SECTOR]
        length = 4 + int.from_bytes(data[2:4], "big")
        yield n // 2, start * SECTOR, data[:length], len(data)


def files(tree):
    return sorted(Path(tree).glob("SCP/[0-9]/AV*.BIN"))


MAPS = 100  # entries of the sector table of SCP/MAIN/AMAP.BIN; one more gives the end of the last map


def maps(path):
    """Yield (map number, byte_offset, script_bytes, room) for the walkable maps in SCP/MAIN/AMAP.BIN: chunks like the
    ones above, found through a table of u32 first sectors where a map ends where the next one starts."""
    buf = Path(path).read_bytes()
    table = struct.unpack(f"<{MAPS + 1}I", buf[:4 * (MAPS + 1)])
    for n in range(MAPS):
        if table[n + 1] > table[n]:
            data = buf[table[n] * SECTOR:table[n + 1] * SECTOR]
            yield n, table[n] * SECTOR, data[:4 + int.from_bytes(data[2:4], "big")], len(data)
