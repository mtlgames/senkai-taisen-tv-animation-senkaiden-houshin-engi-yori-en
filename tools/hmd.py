"""The textures inside the battle models (HMD/HMD0.BIN, HMD1.BIN): list them and draw contact sheets.

    python -X utf8 tools/hmd.py [--out work/gfx/hmd] [--least 24]

An archive starts with a table of sectors (u32, 512 of them). Each entry is a Sony HMD model (id 0x50, offsets in words).
Its textures are "image primitives", 8 words each: 0x02000001, 0x80010007, x y, w h (VRAM words), image offset, CLUT x y,
CLUT w h, CLUT offset (words behind the image top and the CLUT top). The primitive header names both tops in a row; the
image top is the first word behind the last image primitive. Nothing is compressed. See docs/re/graphics.md.
"""
import argparse
import functools
import hashlib
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work" / "tree"
FILES = ("HMD/HMD0.BIN", "HMD/HMD1.BIN")
MARK = struct.pack("<II", 0x02000001, 0x80010007)
SHEET = (1536, 1152)
FIRST = 2000  # number of a picture here + 2000 = its id among the redraws (timscan's ids end at 1236)


def models(data):
    """[(entry, start, end)] of the archive."""
    table = struct.unpack_from("<512I", data)
    out = []
    for n, (a, b) in enumerate(zip(table, table[1:])):
        if b > a:
            out.append((n, a * 2048, b * 2048))
        elif b == 0:
            if a and a * 2048 < len(data):
                out.append((n, a * 2048, len(data)))
            break
    return out


def textures(data, start, end):
    """[(pixels at, words per line, lines, CLUT at, colours)] of one model."""
    out, at = [], data.find(MARK, start, end)
    while at >= 0:  # a model may have more than one run of them, each with its own tops
        found = []
        while data.startswith(MARK, at):
            _, _, _, _, w, h, image, _, _, cw, ch, clut = struct.unpack_from("<IIHHHHIHHHHI", data, at)
            found.append((image, w, h, clut, cw * ch))
            at += 32
        out += run(data, start, end, at, found)
        at = data.find(MARK, at, end)
    return out


def run(data, start, end, top, found):
    """The textures of one run of image primitives that ends at top."""
    word = struct.pack("<I", 0x80000000 | (top - start) // 4)
    at = data.find(word, start, end)  # some headers stand on an odd half-word
    while at >= 0:
        cluts = start + 4 * (struct.unpack_from("<I", data, at + 4)[0] & 0x7FFFFFFF)
        # the CLUTs follow the last picture (of two models they take its last word)
        if top + max(4 * image + 2 * w * h for image, w, h, _, _ in found) <= cluts + 4 < end:
            return [(top + 4 * image, w, h, cluts + 4 * clut, n) for image, w, h, clut, n in found]
        at = data.find(word, at + 1, end)
    print(f"model at {start:#x}: {len(found)} textures, but its header does not name the image top {top - start:#x}")
    return []


def indexes(data, texture):
    """The palette indexes of a texture, one byte a pixel."""
    at, w, h, _, colours = texture
    raw = np.frombuffer(data, np.uint8, w * h * 2, at).reshape(h, w * 2)
    if colours > 16:
        return raw
    out = np.empty((h, w * 4), np.uint8)
    out[:, 0::2], out[:, 1::2] = raw & 15, raw >> 4
    return out


def palette(data, texture):
    """The colours of a texture, 8 bits a channel."""
    raw = np.frombuffer(data, "<u2", texture[4], texture[3])
    return np.stack([(raw & 31) << 3, (raw >> 5 & 31) << 3, (raw >> 10 & 31) << 3], 1).astype(np.uint8)


@functools.lru_cache(None)
def survey():
    """[(number of the picture, file, entry, texture number, texture)] of every texture. The number counts the different
    pictures in the order of the disc; docs/re/graphics.tsv and graphics/battle.py add FIRST to it."""
    seen, out = {}, []
    for name in FILES:
        data = (TREE / name).read_bytes()
        for entry, start, end in models(data):
            for n, texture in enumerate(textures(data, start, end)):
                pixels = colours(data, texture)
                number = seen.setdefault(hashlib.sha1(pixels.tobytes()).hexdigest(), len(seen))
                out.append((number, name, entry, n, texture))
    return out


def colours(data, texture):
    """The picture, RGB."""
    return palette(data, texture)[np.minimum(indexes(data, texture), texture[4] - 1)]


def tim_bytes(number):
    """A picture as the bytes of a TIM, for gfx.Tim."""
    _, name, _, _, (at, w, h, clut, n) = next(row for row in survey() if row[0] == number)
    data = (TREE / name).read_bytes()
    return (struct.pack("<II", 0x10, 9 if n > 16 else 8) + struct.pack("<IHHHH", 12 + 2 * n, 0, 0, n, 1)
            + data[clut:clut + 2 * n] + struct.pack("<IHHHH", 12 + 2 * w * h, 0, 0, w, h) + data[at:at + 2 * w * h])


def patch(drawn):
    """{relative path: bytes} of the archives with pictures replaced. drawn: {number: the TIM's bytes}."""
    out = {}
    for number, name, _, _, (at, w, h, _, _) in survey():
        if number in drawn:
            data = out.setdefault(name, bytearray((TREE / name).read_bytes()))
            data[at:at + 2 * w * h] = drawn[number][-2 * w * h:]
    return {name: bytes(data) for name, data in out.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "work/gfx/hmd"))
    ap.add_argument("--least", type=int, default=24, help="skip textures with no side of this many pixels")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    files = {name: (TREE / name).read_bytes() for name in FILES}
    seen, pictures, rows = set(), [], []
    for number, name, entry, n, texture in survey():
        if number not in seen and max(texture[1] * (2 if texture[4] > 16 else 4), texture[2]) >= a.least:
            pictures.append((number, Image.fromarray(colours(files[name], texture))))
        seen.add(number)
        rows.append(f"{number}\t{name}\t{entry}\t{n}\t{texture[0]:#x}\t{texture[1]}\t{texture[2]}\t{texture[4]}")
    (out / "index.tsv").write_text("id\tfile\tentry\ttexture\toffset\twords\tlines\tcolours\n" + "\n".join(rows) + "\n",
                                   encoding="utf-8", newline="\n")
    sheet, x, y, line, count = None, 0, 0, 0, 0
    for number, picture in sorted(pictures, key=lambda p: (p[1].height, p[1].width)):
        if sheet and x + picture.width > SHEET[0]:
            x, y, line = 0, y + line, 0
        if not sheet or y + picture.height + 12 > SHEET[1]:
            if sheet:
                sheet.save(out / f"sheet{count:02d}.png")
            count += 1
            sheet, x, y, line = Image.new("RGB", SHEET, (40, 40, 60)), 0, 0, 0
        ImageDraw.Draw(sheet).text((x + 1, y), str(number), fill=(255, 255, 0))
        sheet.paste(picture, (x, y + 11))
        x, line = x + max(picture.width, 24) + 3, max(line, picture.height + 13)
    if sheet:
        sheet.save(out / f"sheet{count:02d}.png")
    print(f"{len(rows)} textures, {len(seen)} different, {len(pictures)} on {count} sheets in {out}")


if __name__ == "__main__":
    main()
