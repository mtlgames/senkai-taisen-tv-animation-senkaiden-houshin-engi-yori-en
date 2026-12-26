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
