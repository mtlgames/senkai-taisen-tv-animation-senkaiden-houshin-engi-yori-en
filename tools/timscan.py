"""Find every PS1 TIM image inside the unpacked disc files and render them to PNGs and contact sheets.

    python -X utf8 tools/timscan.py OUT_DIR [--tree work/tree] [--only SUBSTR] [--limit-per-file N]

Writes OUT_DIR/index.tsv (file, offset, bpp, width, height, vram x/y, sha1, png) and one PNG per distinct image.
Identical images (same pixels and palette) are rendered once; index.tsv lists every place they occur.
Containers compressed with anything else (.PRS) are not decoded here: the report names them.
"""
import argparse
import hashlib
import struct
from pathlib import Path

from PIL import Image

import prs

MODES = {0x08: 4, 0x09: 8, 0x02: 16, 0x03: 24, 0x00: 4, 0x01: 8}


def parse(buf, o):
    """Return (bpp, image, vram_xy, size) for a TIM at o, or None."""
    if o + 20 > len(buf) or buf[o:o + 4] != b"\x10\x00\x00\x00":
        return None
    flags = struct.unpack_from("<I", buf, o + 4)[0]
    if flags not in MODES:
        return None
    bpp = MODES[flags]
    p = o + 8
    clut = None
    if flags & 8:
        if p + 12 > len(buf):
            return None
        blen, _cx, _cy, cw, ch = struct.unpack_from("<IHHHH", buf, p)
        if cw not in range(1, 1025) or ch not in range(1, 513) or blen != 12 + cw * ch * 2 or p + blen > len(buf):
            return None
        clut = struct.unpack_from("<%dH" % min(cw, 256), buf, p + 12)
        p += blen
    if p + 12 > len(buf):
        return None
    blen, x, y, w, h = struct.unpack_from("<IHHHH", buf, p)
    if not (0 < w <= 1024 and 0 < h <= 512) or blen != 12 + w * h * 2 or p + blen > len(buf):
        return None
    data = buf[p + 12:p + blen]
    if bpp == 4:
        width = w * 4
        idx = bytearray(width * h)
        idx[0::2] = bytes(b & 15 for b in data)
        idx[1::2] = bytes(b >> 4 for b in data)
    elif bpp == 8:
        width, idx = w * 2, data
    else:
        width, idx = (w if bpp == 16 else w * 2 // 3), None

    def rgb(c):
        return ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)

    img = Image.new("RGB", (width, h))
    if bpp <= 8:
        n = 16 if bpp == 4 else 256
        pal = [rgb(c) for c in (clut or [])][:n]
        if len(pal) < n:  # no palette: grey ramp
            pal = [(i * 255 // (n - 1),) * 3 for i in range(n)]
        img.putdata([pal[i] for i in idx])
    elif bpp == 16:
        img.putdata([rgb(c) for c in struct.unpack("<%dH" % (w * h), data)])
    else:
        rows = b"".join(data[r * w * 2:r * w * 2 + width * 3] for r in range(h))
        img = Image.frombytes("RGB", (width, h), rows)
    return bpp, img, (x, y), p + blen - o


def scan(buf):
    o = buf.find(b"\x10\x00\x00\x00")
    while o >= 0:
        hit = parse(buf, o) if o % 4 == 0 else None
        if hit:
            yield o, hit
            o = buf.find(b"\x10\x00\x00\x00", o + hit[3])
        else:
            o = buf.find(b"\x10\x00\x00\x00", o + 1)


def every(buf):
    """(label, tim) for the plain TIMs in buf, then for those inside its PRSTIM archives ("archive:item+offset")."""
    for off, hit in scan(buf):
        yield f"{off:#x}", hit
    for base in prs.find(buf):
        for k, _p, data in prs.items(buf, base):
            for off, hit in scan(data):
                yield f"{base:#x}:{k}+{off:#x}", hit


def sheets(out, names, per=48, cell=(256, 192)):
    from PIL import ImageDraw
    cols = 6
    for n in range(0, len(names), per):
        part = names[n:n + per]
        sheet = Image.new("RGB", (cols * cell[0], (len(part) + cols - 1) // cols * cell[1]), (90, 0, 90))
        draw = ImageDraw.Draw(sheet)
        for i, name in enumerate(part):
            im = Image.open(out / name)
            im.thumbnail((cell[0] - 4, cell[1] - 14))
            x, y = i % cols * cell[0], i // cols * cell[1]
            sheet.paste(im, (x + 2, y + 12))
            draw.text((x + 2, y), name[:-4], fill=(255, 255, 0))
        sheet.save(out / f"sheet{n // per:03d}.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--tree", default="work/tree")
    ap.add_argument("--only", default="")
    ap.add_argument("--limit-per-file", type=int, default=0)
    a = ap.parse_args()
    tree, out = Path(a.tree), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    seen, names, rows = {}, [], ["file\toffset\tbpp\tw\th\tx\ty\tpng"]
    skip = ("XA", "STR", "VAB", "SEQ")
    for f in sorted(tree.rglob("*")):
        rel = f.relative_to(tree).as_posix()
        if not f.is_file() or rel.split("/")[0] in skip or a.only not in rel:
            continue
        count = 0
        buf = f.read_bytes()
        for where, (bpp, img, (x, y), _size) in every(buf):
            off = where
            key = hashlib.sha1(img.tobytes() + repr(img.size).encode()).hexdigest()
            if key not in seen:
                seen[key] = f"{len(seen):05d}.png"
                img.save(out / seen[key])
                names.append(seen[key])
            rows.append(f"{rel}\t{off}\t{bpp}\t{img.width}\t{img.height}\t{x}\t{y}\t{seen[key]}")
            count += 1
            if a.limit_per_file and count >= a.limit_per_file:
                break
        if count:
            print(f"{rel}: {count}")
    (out / "index.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    sheets(out, names)
    print(f"{len(rows) - 1} TIMs, {len(names)} distinct -> {out}")


if __name__ == "__main__":
    main()
