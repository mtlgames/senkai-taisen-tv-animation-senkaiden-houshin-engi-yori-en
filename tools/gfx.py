"""English versions of the images with Japanese drawn in them (docs/graphics-brief.md, docs/re/graphics.tsv).

    python -X utf8 tools/gfx.py info ID...              format, palettes, places of an image
    python -X utf8 tools/gfx.py render [ID... | MODULE] draw the redraws into work/gfx/en/, original | English sheets
    python -X utf8 tools/gfx.py check                   every row of graphics.tsv is redrawn or marked kept (exit code)

The redraws are code, in graphics/*.py: @redraw(ID) functions that change a Tim taken from the user's own disc, so no
original art is in the repo. The build calls patch(): same-size edits of the TIMs, recompressed into the same space.
"""
import argparse
import functools
import hashlib
import importlib
import os
import struct
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import hmd
import prs

ROOT = Path(__file__).resolve().parent.parent
TREE, WORK = ROOT / "work/tree", ROOT / "work/gfx"
SURVEY = ROOT / "docs/re/graphics.tsv"
FONTS = ROOT / "fonts"
REDRAWS = {}


def redraw(*ids):
    """Register a function that draws the English into image(s) `ids`: f(tim) or, with several ids, f(tim, id)."""
    def add(f):
        for i in ids:
            if i in REDRAWS:
                raise ValueError(f"{i:05d} is redrawn twice")
            REDRAWS[i] = f if len(ids) == 1 else functools.partial(f, ident=i)
        return f
    return add


class Tim:
    """A TIM as arrays: px[y, x] palette indices (4/8 bit) or 16-bit colours, pals[n] = raw 16-bit colours."""

    def __init__(self, data):
        self.head = bytes(data[:8])
        flags = struct.unpack_from("<I", data, 4)[0]
        self.bpp = {0: 4, 1: 8, 2: 16, 3: 24}[flags & 7]
        p, self.clut, self.pals = 8, b"", None
        if flags & 8:
            size, _, _, w, h = struct.unpack_from("<IHHHH", data, p)
            self.clut = bytes(data[p:p + size])
            n = 16 if self.bpp == 4 else 256
            colours = np.frombuffer(self.clut, "<u2", w * h, 12)
            self.pals = colours[:len(colours) // n * n].reshape(-1, n) if len(colours) >= n else colours.reshape(1, -1)
            p += size
        self.size, _, _, w, h = struct.unpack_from("<IHHHH", data, p)
        self.pix_head = bytes(data[p:p + 12])
        body = np.frombuffer(data, np.uint8, w * h * 2, p + 12)
        if self.bpp == 16:
            self.px = body.view("<u2").reshape(h, w).copy()
        elif self.bpp == 24:  # px[y, x] = R, G, B
            self.rows = body.reshape(h, w * 2).copy()
            self.px = self.rows[:, :w * 2 // 3 * 3].reshape(h, -1, 3).copy()
        elif self.bpp == 8:
            self.px = body.reshape(h, w * 2).copy()
        else:
            self.px = np.stack([body & 15, body >> 4], 1).reshape(h, w * 4).copy()
        self.orig = self.px.copy()
        self.length = p + self.size

    def bytes(self):
        if self.bpp == 4:
            body = (self.px[:, 0::2] | self.px[:, 1::2] << 4).astype(np.uint8)
        elif self.bpp == 24:
            body = self.rows.copy()
            body[:, :self.px.shape[1] * 3] = self.px.reshape(len(body), -1)
        else:
            body = self.px
        return self.head + self.clut + self.pix_head + body.tobytes()

    # --- colours

    def colours(self, pal=0):
        """RGB (0-255) of each index of palette `pal`."""
        c = self.pals[pal].astype(int)
        return np.stack([(c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3], 1)

    def rgb(self, pal=0, px=None):
        px = self.px if px is None else px
        if self.bpp == 24:
            return px
        if self.bpp == 16:
            c = px.astype(int)
            return np.stack([(c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3], 2).astype(np.uint8)
        return self.colours(pal)[px].astype(np.uint8)

    def image(self, pal=0, px=None):
        return Image.fromarray(self.rgb(pal, px))

    def used(self, box=None):
        """Indices the original has inside box (x0, y0, x1, y1)."""
        x0, y0, x1, y1 = box or (0, 0, self.px.shape[1], self.px.shape[0])
        return np.unique(self.orig[y0:y1, x0:x1])

    def put_rgb(self, x, y, rgb, mask=None, pal=0, allowed=None):
        """Write an RGB picture at x, y in the nearest colours of `allowed` indices (default: those the whole
        original uses, without fully transparent ones). mask: bool array, False leaves the pixel alone."""
        rgb = np.asarray(rgb, dtype=int)[..., :3]
        h, w = rgb.shape[:2]
        mask = np.ones((h, w), bool) if mask is None else np.asarray(mask, bool)
        if self.bpp == 16:
            new = (rgb[..., 0] >> 3 | rgb[..., 1] >> 3 << 5 | rgb[..., 2] >> 3 << 10).astype(np.uint16)
            new |= self.px[y:y + h, x:x + w] & 0x8000
            new[new == 0] = 0x8000  # 0 is transparent
        elif self.bpp == 24:
            new = rgb.clip(0, 255).astype(np.uint8)
        else:
            allowed = np.array([i for i in (self.used() if allowed is None else allowed)
                                if allowed is not None or self.pals[pal][i]], int)
            table = self.colours(pal)[allowed]
            flat = rgb.reshape(-1, 3)
            near = np.empty(len(flat), int)
            for k in range(0, len(flat), 4096):
                diff = flat[k:k + 4096, None, :] - table[None]
                near[k:k + 4096] = (diff * diff * (3, 6, 1)).sum(2).argmin(1)
            new = allowed[near].reshape(h, w).astype(self.px.dtype)
        view = self.px[y:y + h, x:x + w]
        view[mask] = new[mask]

    def fill(self, box, index):
        x0, y0, x1, y1 = box
        self.px[y0:y1, x0:x1] = index

    def put_ramp(self, x, y, alpha, ramp, mask=None):
        """Write a coverage picture (0-255) through `ramp`, a list of indices from background to full ink."""
        alpha = np.asarray(alpha, int)
        new = np.asarray(ramp)[(alpha * (len(ramp) - 1) + 127) // 255].astype(self.px.dtype)
        h, w = new.shape
        view = self.px[y:y + h, x:x + w]
        mask = np.ones((h, w), bool) if mask is None else np.asarray(mask, bool)
        view[mask] = new[mask]

    def ramp(self, box=None, pal=0):
        """Anti-aliased light text on a dark ground: the ground (the commonest index in box), then the original's
        lighter indices from dark to light."""
        used = self.used(box)
        x0, y0, x1, y1 = box or (0, 0, self.px.shape[1], self.px.shape[0])
        ground = int(np.bincount(self.orig[y0:y1, x0:x1].ravel()).argmax())
        weights = np.array([3, 6, 1])
        light = {int(i): int(self.colours(pal)[i] @ weights) for i in used}
        keep = [ground]
        for i in sorted(light, key=light.get):
            if light[i] > light[keep[-1]]:
                keep.append(i)
        return keep


# --- text

@functools.lru_cache(None)
def font(name, size, weight=None):
    f = ImageFont.truetype(str(FONTS / name), size)
    if weight:
        f.set_variation_by_axes([weight])
    return f


def text(string, name, size, weight=None, spacing=0, stroke=0, align="center", leading=0, scale=4, stretch=1.0):
    """Coverage (0-255 array) of anti-aliased text, cropped to its ink. Lines at \\n; spacing between letters and
    leading between lines in final pixels; stretch < 1 narrows it."""
    f = font(name, size * scale, weight)
    ascent, descent = f.getmetrics()
    lines = []
    for line in string.split("\n"):
        width = f.getlength(line) + spacing * scale * max(0, len(line) - 1)
        lines.append((line, width))
    step = ascent + descent + leading * scale
    pad = (stroke + 2) * scale
    canvas = Image.new("L", (int(max(w for _, w in lines)) + 2 * pad + size * scale, step * len(lines) + 2 * pad + size * scale))
    draw = ImageDraw.Draw(canvas)
    widest = max(w for _, w in lines)
    for n, (line, width) in enumerate(lines):
        x = pad + size * scale // 2 + {"left": 0, "center": (widest - width) / 2, "right": widest - width}[align]
        y = pad + size * scale // 2 + n * step
        if not spacing:
            draw.text((x, y), line, 255, f, stroke_width=round(stroke * scale))
        else:
            for ch in line:
                draw.text((x, y), ch, 255, f, stroke_width=round(stroke * scale))
                x += f.getlength(ch) + spacing * scale
    canvas = canvas.crop(canvas.getbbox())
    w, h = max(1, round(canvas.width * stretch / scale)), max(1, round(canvas.height / scale))
    return np.asarray(canvas.resize((w, h), Image.BOX))


def fit(string, name, width, height, biggest=60, **kw):
    """text() at the largest size whose ink fits width x height."""
    for size in range(biggest, 4, -1):
        cover = text(string, name, size, **kw)
        if cover.shape[1] <= width and cover.shape[0] <= height:
            return cover
    raise ValueError(f"{string!r} does not fit {width}x{height}")


def line(string, name, size, width, height, base, x=None, stroke=0, scale=4, least=8):
    """One line of text in a height x width coverage array with its baseline on row `base`, centred or from
    column x; smaller than `size` if it would not fit the width. Lines of one set stay level this way."""
    for s in range(size, least - 1, -1):
        f = font(name, s * scale)
        left, _, right, _ = f.getbbox(string, stroke_width=stroke * scale, anchor="ls")
        if (right - left) / scale <= width - (x or 0):
            break
    else:
        raise ValueError(f"{string!r} does not fit {width} pixels")
    canvas = Image.new("L", (width * scale, height * scale))
    at = (width * scale - right + left) / 2 if x is None else x * scale
    ImageDraw.Draw(canvas).text((at - left, base * scale), string, 255, f, anchor="ls", stroke_width=stroke * scale)
    return np.asarray(canvas.resize((width, height), Image.BOX))


def pixel(string, name, size, spacing=None):
    """Hard-edged text (bool array, cropped) for a pixel font at its native size."""
    f = font(name, size)
    canvas = Image.new("1", (int(f.getlength(string)) + 40 + 8 * len(string), size * 3))
    draw = ImageDraw.Draw(canvas)
    draw.fontmode = "1"
    x = 10
    if spacing is None:
        draw.text((x, size // 2), string, 1, f)
    else:
        for ch in string:
            draw.text((x, size // 2), ch, 1, f)
            x += int(f.getlength(ch)) + spacing
    return np.asarray(canvas.crop(canvas.getbbox()))


def grow(mask, r=1, corners=True):
    """The mask (bool or coverage) fattened by r pixels, same shape: draw it first for an outline."""
    out = np.asarray(mask)
    for _ in range(r):
        p = np.pad(out, 1)
        views = [p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]
        if corners:
            views += [p[:-2, :-2], p[:-2, 2:], p[2:, :-2], p[2:, 2:]]
        out = np.maximum.reduce(views)
    return out


def centre(cover, width, height):
    """The array in the middle of a zero array of height x width."""
    out = np.zeros((height, width), cover.dtype)
    h, w = cover.shape
    if h > height or w > width:
        raise ValueError(f"{w}x{h} does not fit {width}x{height}")
    y, x = (height - h) // 2, (width - w) // 2
    out[y:y + h, x:x + w] = cover
    return out


def rotate(cover, degrees):
    """Rotated counter-clockwise, with room for the corners, cropped to the ink."""
    im = Image.fromarray(np.asarray(cover, np.uint8)).rotate(degrees, Image.BICUBIC, expand=True)
    return np.asarray(im.crop(im.getbbox()))


def blend(rgb, cover, colour):
    """rgb with `colour` laid over it by coverage. Both arrays cover the same area."""
    a = np.asarray(cover, float)[..., None] / 255
    return (np.asarray(rgb, float) * (1 - a) + np.asarray(colour, float) * a).round().astype(int)


def inpaint(rgb, mask, rounds=400):
    """rgb with the masked pixels filled smoothly from their surroundings (for signs and plain backgrounds)."""
    out, mask = np.asarray(rgb, float).copy(), np.asarray(mask, bool)
    known = ~mask
    # nearest known colours first, then relax
    while not known.all():
        p, k = np.pad(out * known[..., None], ((1, 1), (1, 1), (0, 0))), np.pad(known.astype(float), 1)
        total = p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]
        count = k[:-2, 1:-1] + k[2:, 1:-1] + k[1:-1, :-2] + k[1:-1, 2:]
        new = ~known & (count > 0)
        if not new.any():
            raise ValueError("nothing to fill from")
        out[new] = total[new] / count[new][:, None]
        known |= new
    for _ in range(rounds):
        p = np.pad(out, ((1, 1), (1, 1), (0, 0)), "edge")
        out[mask] = ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)[mask]
    return out.round().astype(int)


# --- where the images are

@functools.lru_cache(None)
def places():
    """{id: [(file, archive base or None, item, offset)]} from timscan's index."""
    index = WORK / "tim/index.tsv"
    if not index.exists():
        sys.exit("no work/gfx/tim/index.tsv: run python -X utf8 tools/timscan.py work/gfx/tim")
    out = defaultdict(list)
    for line in index.read_text(encoding="utf-8").splitlines()[1:]:
        row = line.split("\t")
        if ":" in row[1]:
            base, rest = row[1].split(":")
            item, off = rest.split("+")
            spot = (row[0], int(base, 16), int(item), int(off, 16))
        else:
            spot = (row[0], None, 0, int(row[1], 16))
        out[int(row[7][:5])].append(spot)
    return dict(out)


def load(ident):
    if ident >= hmd.FIRST:
        return Tim(hmd.tim_bytes(ident - hmd.FIRST))
    rel, base, item, off = places()[ident][0]
    buf = (TREE / rel).read_bytes()
    if base is None:
        return Tim(buf[off:])
    p = base + struct.unpack_from("<I", buf, base + 16 + 4 * item)[0]
    return Tim(prs.decompress(buf[p + 12:p + 12 + struct.unpack_from("<I", buf, p + 8)[0]])[off:])


def modules():
    sys.path.insert(0, str(ROOT))
    for path in sorted((ROOT / "graphics").glob("*.py")):
        if path.stem != "__init__":
            importlib.import_module(f"graphics.{path.stem}")


def draw(ident):
    tim = load(ident)
    REDRAWS[ident](tim)
    if tim.px.shape != tim.orig.shape or tim.px.dtype != tim.orig.dtype:
        raise ValueError(f"{ident:05d}: the redraw changed the image's shape or type")
    return tim


# --- into the build

def compressed(data):
    """prs.compress with a cache on disk (the big scenes take a second each)."""
    path = WORK / "prs" / hashlib.sha1(data).hexdigest()
    if path.exists():
        return path.read_bytes()
    out = prs.compress(data)
    if prs.decompress(out) != data:
        raise ValueError("compressor round trip failed")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(f".{os.getpid()}")  # several processes pack side by side
    temp.write_bytes(out)
    os.replace(temp, path)
    return out


def item(data):
    stream = compressed(data)
    return struct.pack("<III", 0, len(stream) + 4, len(stream)) + stream


def rebuild(buf, base, new):
    """The archive at buf[base] with items replaced (new: {item: raw bytes}), in the space it had."""
    count, total = struct.unpack_from("<II", buf, base + 8)
    offsets = struct.unpack_from("<%dI" % count, buf, base + 16)
    parts, at = [], 16 + 4 * count
    table = []
    for k, off in enumerate(offsets):
        size = struct.unpack_from("<I", buf, base + off + 8)[0]
        part = bytes(buf[base + off:base + off + 12 + size])
        if k in new:
            part = item(new[k])
        parts.append(part)
        at += len(part)
    # too big: pack untouched pictures again, too (this packer is a little better than the original's)
    for k in sorted((k for k in range(count) if k not in new), key=lambda k: -len(parts[k])):
        if at <= total:
            break
        again = item(prs.decompress(parts[k][12:]))
        if len(again) < len(parts[k]):
            at -= len(parts[k]) - len(again)
            parts[k] = again
    at = 16 + 4 * count
    for part in parts:
        table.append(at)
        at += len(part)
    if at > total:
        raise ValueError(f"the archive needs {at} bytes, it has {total}")
    body = prs.MAGIC + struct.pack("<II", count, total) + struct.pack("<%dI" % count, *table) + b"".join(parts)
    return body + bytes(total - len(body))


def swaps():
    """{relative path: [(original bytes, redrawn bytes of the same length)]} for every file with a redrawn image. The
    text insertion moves scenes inside their file, so the build swaps by content, not by offset."""
    out = {}
    for rel, new in patch().items():
        old = (TREE / rel).read_bytes()
        if rel in hmd.FILES:  # nothing moves in there
            out[rel] = [(old, new)]
            continue
        pairs, spots = {}, sorted({(b, 0) if b is not None else (None, o) for i in REDRAWS if i < hmd.FIRST
                                   for r, b, _k, o in places()[i] if r == rel}, key=str)
        for base, off in spots:
            if base is None:
                size = Tim(old[off:]).length
            else:
                off, size = base, struct.unpack_from("<I", old, base + 12)[0]
            # a file may hold the same picture twice (BTL/BD.BIN): one pair swaps every copy
            if pairs.setdefault(old[off:off + size], new[off:off + size]) != new[off:off + size]:
                raise ValueError(f"{rel} {off:#x}: two redraws of the same original")
        out[rel] = list(pairs.items())
    return out


def apply(out, changed):
    """Put the redraws into the build folder `out` (files of `changed` are there already, the others come from the
    disc). Returns every changed relative path."""
    changed = {Path(c) for c in changed}
    for rel, pairs in swaps().items():
        rel = Path(rel)
        target = out / rel
        data = (target if rel in changed else TREE / rel).read_bytes()
        for old, new in pairs:
            if old not in data:
                raise ValueError(f"{rel}: an image archive of the original is not in the built file")
            data = data.replace(old, new)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        changed.add(rel)
    return sorted(changed)


def put(buf, off, data):
    """The pixels of the TIM `data` over those of the TIM at buf[off]. That one keeps its header and palette: copies of a
    picture in several files have their own places in video memory, and some their own transparency bits."""
    start = 8 + (struct.unpack_from("<I", data, 8)[0] if data[4] & 8 else 0) + 12
    own = off + 8 + (struct.unpack_from("<I", buf, off + 8)[0] if buf[off + 4] & 8 else 0) + 12
    if own - off != start or buf[own - 4:own] != data[start - 4:start]:
        raise ValueError(f"the picture at {off:#x} has another size than its copy")
    buf[own:off + len(data)] = data[start:]


def patch():
    """{relative path: bytes} of every file with a redrawn image."""
    modules()
    edits = defaultdict(dict)  # (file, archive) -> item -> {offset: bytes}
    out = {}
    with ProcessPoolExecutor(6) as pool:
        battle = {}
        for ident, data in pool.map(draw_job, sorted(REDRAWS), chunksize=4):
            if ident >= hmd.FIRST:
                battle[ident - hmd.FIRST] = data
                continue
            for rel, base, item, off in places()[ident]:
                edits[rel, base].setdefault(item, {})[off] = data
        for (rel, base), items in edits.items():
            buf = out.setdefault(rel, bytearray((TREE / rel).read_bytes()))
            if base is None:
                for off, data in items[0].items():
                    put(buf, off, data)
        jobs = [(rel, base, items) for (rel, base), items in edits.items() if base is not None]
        failed = []
        for rel, base, block, error in pool.map(archive_job,jobs):
            if error:
                failed.append(f"{rel} {base:#x}: {error}")
            else:
                out[rel][base:base + len(block)] = block
    if failed:
        raise ValueError("\n".join(failed))
    return {**{rel: bytes(buf) for rel, buf in out.items()}, **hmd.patch(battle)}


def draw_job(ident):
    if not REDRAWS:
        modules()
    return ident, draw(ident).bytes()


def archive_job(job):
    rel, base, items = job
    buf = (TREE / rel).read_bytes()
    new = {}
    for k, edits in items.items():
        p = base + struct.unpack_from("<I", buf, base + 16 + 4 * k)[0]
        raw = bytearray(prs.decompress(buf[p + 12:p + 12 + struct.unpack_from("<I", buf, p + 8)[0]]))
        for off, data in edits.items():
            put(raw, off, data)
        new[k] = bytes(raw)
    try:
        return rel, base, rebuild(buf, base, new), None
    except ValueError as err:
        return rel, base, None, str(err)


# --- commands

def survey():
    lines = SURVEY.read_text(encoding="utf-8").splitlines()
    head = lines[0].split("\t")
    return [dict(zip(head, line.split("\t"))) for line in lines[1:]]


def best_palette(tim):
    return 0 if tim.pals is None or len(tim.pals) == 1 else None


def render(names, zoom=2, pal=None):
    modules()
    wanted = []
    for n in names:
        if n.isdigit():
            wanted.append(int(n))
        else:
            wanted += [i for i, f in REDRAWS.items() if (getattr(f, "func", f)).__module__ == f"graphics.{n}"]
    out = WORK / "en"
    out.mkdir(parents=True, exist_ok=True)
    for ident in sorted(wanted or REDRAWS):
        tim = draw(ident)
        pals = [pal] if pal is not None else [0]
        shots = [tim.image(p, px) for p in pals for px in (tim.orig, tim.px)]
        shots[-1].save(out / f"{ident:05d}.png")
        gap = 4
        sheet = Image.new("RGB", (sum(s.width * zoom + gap for s in shots), shots[0].height * zoom), (90, 0, 90))
        x = 0
        for s in shots:
            sheet.paste(s.resize((s.width * zoom, s.height * zoom), Image.NEAREST), (x, 0))
            x += s.width * zoom + gap
        sheet.save(out / f"{ident:05d}_cmp.png")
        changed = tim.px != tim.orig
        if tim.bpp == 24:
            changed = changed.any(2)
        ys, xs = np.nonzero(changed)
        area = f"{xs.min()},{ys.min()}-{xs.max() + 1},{ys.max() + 1}" if len(xs) else "NOTHING"
        print(f"{ident:05d} {int(changed.sum())} pixels changed, box {area}")


def check():
    """Rows without an English text or a 'kept: reason', redraws that change nothing, archives that do not fit."""
    modules()
    bad = 0
    for row in survey():
        ident, en = int(row["id"]), row.get("en", "")
        kept = en.startswith("kept: ")
        problem = None
        if not en:
            problem = "no English and not marked kept"
        elif kept and ident in REDRAWS:
            problem = "marked kept, but redrawn"
        elif not kept and ident not in REDRAWS:
            problem = "not redrawn"
        if problem:
            bad += 1
            print(f"{row['id']} {row['text'][:40]}: {problem}")
    try:
        files = patch()
        for number, rel, _, _, (at, w, h, _, _) in hmd.survey():
            if number + hmd.FIRST in REDRAWS and (TREE / rel).read_bytes()[at:at + 2 * w * h] == files[rel][at:at + 2 * w * h]:
                bad += 1
                print(f"{number + hmd.FIRST:05d} changes nothing in {rel} {at:#x}")
        for ident in sorted(i for i in REDRAWS if i < hmd.FIRST):  # by the files, so one that never lands shows, too
            for rel, base, _item, off in places()[ident]:
                a, b = (max(base or off, 0), None if base is None else base + struct.unpack_from(
                    "<I", files[rel], base + 12)[0])
                if (TREE / rel).read_bytes()[a:b] == files[rel][a:b]:
                    bad += 1
                    print(f"{ident:05d} changes nothing in {rel} {a:#x}")
        print(f"{len(REDRAWS)} images redrawn, {len(files)} files change")
    except ValueError as err:
        bad += 1
        print(err)
    print(f"{bad} problems")
    return 1 if bad else 0


def info(names):
    for n in names:
        tim = load(int(n))
        print(f"{int(n):05d} {tim.bpp} bit, {tim.px.shape[1]}x{tim.px.shape[0]}, "
              f"{0 if tim.pals is None else len(tim.pals)} palettes; places:")
        for p in places()[int(n)][:6]:
            print("   ", p)
        for k, pal in enumerate([] if tim.pals is None else tim.pals[:16] if tim.bpp == 4 else []):
            print(f"   pal {k}: " + " ".join(f"{c:04x}" for c in pal))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("info", "render", "check"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--pal", type=int, help="palette to show a many-palette image in")
    ap.add_argument("--zoom", type=int, default=2)
    a = ap.parse_args()
    if a.command == "info":
        info(a.names)
    elif a.command == "render":
        render(a.names, a.zoom, a.pal)
    else:
        return check()
    return 0


if __name__ == "__main__":
    import gfx  # one registry: graphics/*.py and the worker processes import this module by name
    sys.exit(gfx.main())
