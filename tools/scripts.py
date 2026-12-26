"""The script chunks in SCP/1..9/AV*.BIN (layout in docs/re/text.md)."""
import struct
from pathlib import Path

SECTOR = 2048


def chunks(path):
    """Yield (index, byte_offset, script_bytes, room) for every script chunk of one AV file."""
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
        length = int.from_bytes(data[2:4], "big")
        yield n // 2, start * SECTOR, data[:length], len(data)


def files(tree):
    return sorted(Path(tree).glob("SCP/[0-9]/AV*.BIN"))
