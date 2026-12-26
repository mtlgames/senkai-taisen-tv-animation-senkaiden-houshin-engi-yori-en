"""The game's "PRSTIM" archives: LZ-compressed items, mostly TIM images (docs/re/graphics.md).

Archive: b"PRSTIM\\0\\0", u32 count, u32 total size, u32 item_offset[count] (from the magic).
Item: u32 0, u32 ?, u32 compressed_size, then compressed_size bytes of stream.
Stream (decompressor at 0x800602b4 in SLPS_027.36), control byte c:
  c < 0x80        match: distance = c<<4 | next>>4, length = (next & 15) + 2, over a zero-filled 0x800 ring
  0x80..0xBF      (c & 0x3F) + 1 literal bytes
  0xC0..0xDF      the next ((c>>3)&3)+1 bytes, repeated (c & 7) + 2 times
  0xE0..0xFF      as above with repeat count ((c & 7) << 8 | next) + 2
"""
import struct

MAGIC = b"PRSTIM\x00\x00"


def decompress(src):
    out = bytearray()
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c < 0x80:
            dist = c << 4 | src[i + 1] >> 4
            length = (src[i + 1] & 15) + 2
            i += 2
            start = len(out)
            for k in range(length):
                p = start - dist + k
                if p >= start:
                    p -= 0x800
                out.append(out[p] if p >= 0 else 0)
        elif c < 0xC0:
            length = (c & 0x3F) + 1
            out += src[i + 1:i + 1 + length]
            i += 1 + length
        else:
            period = (c >> 3 & 3) + 1
            if c < 0xE0:
                count, i = (c & 7) + 2, i + 1
            else:
                count, i = ((c & 7) << 8 | src[i + 1]) + 2, i + 2
            out += bytes(src[i:i + period]) * count
            i += period
    return bytes(out)


def _match(src, i):
    """(longest length, start) of an earlier copy of src[i:], over the 0x800 ring; length 0 if under 2.
    A copy must end before i: the game's decoder does not repeat bytes it is still writing."""
    low, best, at = max(0, i - 0x7FF), 0, 0
    length = 2
    while length <= 17 and i + length <= len(src):
        p = src.rfind(src[i:i + length], low, i)
        if p < 0:
            break
        # the same place may go on matching: take all of it before searching again
        while length < 17 and i + length < len(src) and p + length < i and src[p + length] == src[i + length]:
            length += 1
        best, at = length, p
        length += 1
    return best, at


def compress(src):
    """The shortest stream for src (dynamic programming from the end; only literal-run headers are estimated)."""
    n = len(src)
    runs = []  # per period: how many bytes from i on repeat the byte `period` earlier
    for period in (1, 2, 3, 4):
        same = [0] * (n + 1)
        for i in range(n - period - 1, -1, -1):
            same[i] = same[i + 1] + 1 if src[i] == src[i + period] else 0
        runs.append(same)
    cost = [0] * (n + 1)
    lit = [0] * (n + 1)  # length of the literal run that starts here, when a literal is chosen
    step = [None] * n
    for i in range(n - 1, -1, -1):
        run = lit[i + 1] % 64
        best, how = cost[i + 1] + 1 + (0 if run else 1), None
        length, at = _match(src, i)
        for k in range(2, length + 1):
            if cost[i + k] + 2 < best:
                best, how = cost[i + k] + 2, ("m", k, i - at)
        for period in (1, 2, 3, 4):
            most = min(runs[period - 1][i] // period + 1, 2049) if runs[period - 1][i] else 1
            for count in {most, min(most, 9)} if most > 1 else ():
                price = cost[i + count * period] + period + (1 if count <= 9 else 2)
                if price < best:
                    best, how = price, ("r", count, period)
        cost[i], step[i] = best, how
        lit[i] = lit[i + 1] + 1 if how is None else 0
    out, i = bytearray(), 0
    while i < n:
        if step[i] is None:
            k = i
            while k < n and step[k] is None and k - i < 64:
                k += 1
            out.append(0x80 | k - i - 1)
            out += src[i:k]
            i = k
        elif step[i][0] == "m":
            _, length, dist = step[i]
            out += bytes((dist >> 4, (dist & 15) << 4 | length - 2))
            i += length
        else:
            _, count, period = step[i]
            if count <= 9:
                out.append(0xC0 | period - 1 << 3 | count - 2)
            else:
                out += bytes((0xE0 | period - 1 << 3 | count - 2 >> 8, count - 2 & 0xFF))
            out += src[i:i + period]
            i += count * period
    return bytes(out)


def items(buf, base):
    """Yield (index, item_offset, data) for the archive whose magic is at buf[base]."""
    count = struct.unpack_from("<I", buf, base + 8)[0]
    if not 0 < count < 2048:
        return
    for k, off in enumerate(struct.unpack_from("<%dI" % count, buf, base + 16)):
        p = base + off
        if p + 12 > len(buf):
            return
        size = struct.unpack_from("<I", buf, p + 8)[0]
        yield k, p, decompress(buf[p + 12:p + 12 + size])


def find(buf):
    o = buf.find(MAGIC)
    while o >= 0:
        yield o
        o = buf.find(MAGIC, o + 8)
