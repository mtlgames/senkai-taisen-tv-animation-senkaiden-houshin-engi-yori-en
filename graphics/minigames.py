"""Minigame art: the 3-2-1 plates, result sheets, score words, timer labels and buttons.

These are 4-bit sheets whose palettes are colour variants of one drawing, so everything is drawn in palette
indices, each piece with the indices its original letters use."""
import numpy as np
from PIL import Image

import gfx
from gfx import redraw

SHOUT = "Bangers-Regular.ttf"
PLAIN = "BarlowCondensed-SemiBold.ttf"

# 3x5 pixel capitals for the places too small for a font; make them taller by repeating rows
GLYPHS = {
    "A": ".#. #.# ### #.# #.#", "C": ".## #.. #.. #.. .##", "E": "### #.. ##. #.. ###", "F": "### #.. ##. #.. #..",
    "L": "#.. #.. #.. #.. ###", "O": ".#. #.# #.# #.# .#.", "P": "##. #.# ##. #.. #..", "R": "##. #.# ##. #.# #.#",
    "T": "### .#. .#. .#. .#.", "!": "# # # . #",
}
# the shoulder buttons' names, bold, one set for each height of plate
BUTTONS = {
    6: {"R": "#####. ##..## ##..## #####. ##.##. ##..##", "L": "##.... ##.... ##.... ##.... ##.... ######",
        "1": "..##.. .###.. ..##.. ..##.. ..##.. ######", "2": ".####. ##..## ...##. ..##.. .##... ######"},
    8: {"R": "######. ##...## ##...## ######. ####... ##.##.. ##..##. ##...##",
        "L": "##..... ##..... ##..... ##..... ##..... ##..... ####### #######",
        "1": "...##.. ..###.. .####.. ...##.. ...##.. ...##.. .###### .######"},
}


def glyphs(rows):
    return np.array([[c == "#" for c in row] for row in rows.split()])


def tiny(string, height=5, gap=1):
    """Bool mask of `string` in the pixel capitals, `height` rows high."""
    parts = []
    for ch in string:
        parts += [glyphs(GLYPHS[ch]), np.zeros((5, gap), bool)]
    mask = np.hstack(parts[:-1])
    return mask[[y * 5 // height for y in range(height)]]


# heavy capitals with two-pixel stems, for small words that a shrunk font turns to mush
HEAVY = {
    "A": ".####. ##..## ##..## ###### ##..## ##..## ##..##", "C": ".##### ##.... ##.... ##.... ##.... ##.... .#####",
    "D": "#####. ##..## ##..## ##..## ##..## ##..## #####.", "E": "###### ##.... ##.... #####. ##.... ##.... ######",
    "F": "###### ##.... ##.... #####. ##.... ##.... ##....", "G": ".####. ##..## ##.... ##.### ##..## ##..## .####.",
    "H": "##..## ##..## ##..## ###### ##..## ##..## ##..##", "I": "#### .##. .##. .##. .##. .##. ####",
    "L": "##.... ##.... ##.... ##.... ##.... ##.... ######", "M": "##...## ###.### ####### ##.#.## ##...## ##...## ##...##",
    "N": "##..## ###.## ###.## ###### ##.### ##.### ##..##", "O": ".####. ##..## ##..## ##..## ##..## ##..## .####.",
    "P": "#####. ##..## ##..## #####. ##.... ##.... ##....", "R": "#####. ##..## ##..## #####. ####.. ##.##. ##..##",
    "S": ".##### ##.... ##.... .####. ....## ....## #####.", "T": "###### ..##.. ..##.. ..##.. ..##.. ..##.. ..##..",
    "!": "## ## ## ## ## .. ##",
}


def heavy(string, width, height, gap=2, space=2):
    """Bool mask of `string` in the heavy capitals: letters about `width` wide and `height` high."""
    parts = []
    for ch in string:
        if ch == " ":
            parts.append(np.zeros((height, space), bool))
            continue
        g = glyphs(HEAVY[ch])
        h, w = g.shape
        wide = w if ch == "M" else max(2, round(w * width / 6))  # M loses its middle if narrowed
        g = g[(np.arange(height) * 2 + 1) * h // (2 * height)][:, (np.arange(wide) * 2 + 1) * w // (2 * wide)]
        parts += [g, np.zeros((height, gap), bool)]
    return np.hstack(parts[:-1])


def button(name, height):
    gap = np.zeros((height, 2), bool)
    return np.hstack([glyphs(BUTTONS[height][name[0]]), gap, glyphs(BUTTONS[height][name[1]])])


def fat(string, font, width, height, least=0.45, stroke=0, cut=110, spacing=0):
    """Bool mask of the largest `string` `height` high, narrowed to `width` (down to `least` of its shape)."""
    for size in range(70, 4, -1):
        # drawn four times too big and boxed down here: gfx.text takes only whole-pixel strokes
        big = Image.fromarray(gfx.text(string, font, size * 4, stroke=round(stroke * 4), scale=1,
                                       spacing=round(spacing * 4)))
        w, h = max(1, round(big.width / 4)), max(1, round(big.height / 4))
        if h > height:
            continue
        if w > width:
            if width / w < least:
                continue
            w = width
        return np.asarray(big.resize((w, h), Image.BOX)) >= cut
    raise ValueError(f"{string!r} does not fit {width}x{height}")


def shift(mask, dx, dy):
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = mask[max(-dy, 0):h + min(-dy, 0),
                                                                   max(-dx, 0):w + min(-dx, 0)]
    return out


def place(mask, cx, cy, shape):
    """The mask centred on (cx, cy) in a sheet-sized array."""
    out = np.zeros(shape, bool)
    h, w = mask.shape
    x, y = int(cx - w / 2), int(cy - h / 2)
    out[y:y + h, x:x + w] = mask
    return out


def profile(tim, box, allowed):
    """The commonest of the `allowed` indices on each row of the original letters, top to bottom."""
    x0, y0, x1, y1 = box
    out = []
    for row in tim.orig[y0:y1, x0:x1]:
        values = row[np.isin(row, allowed)]
        if values.size >= 3:
            out.append(int(np.bincount(values).argmax()))
    return out


def gradient(tim, mask, colours):
    """Paint the mask with a top-to-bottom list of indices spread over its height."""
    ys, xs = np.nonzero(mask)
    at = (ys - ys.min()) * (len(colours) - 1) / max(1, ys.max() - ys.min())
    tim.px[ys, xs] = np.asarray(colours)[np.rint(at).astype(int)]


def outline(tim, mask, rings):
    """One-pixel rings round the mask, innermost first."""
    done = mask
    for index in rings:
        wider = gfx.grow(done, 1)
        tim.px[wider & ~done] = index
        done = wider


def retexture(tim, box, ground, seed=1):
    """Replace the letters in box (every index not in `ground`, and one pixel round them) with nearby ground."""
    x0, y0, x1, y1 = box
    view = tim.px[y0:y1, x0:x1]
    bad = gfx.grow(~np.isin(view, ground), 1)
    around = tim.orig[y0:y1, x0 - 6:x1 + 6]
    good = np.isin(around, ground)
    good[:, 6:-6] &= ~bad
    gy, gx = np.nonzero(good)
    values = around[gy, gx]
    gx = gx - 6
    rng = np.random.default_rng(seed)
    for y, x in zip(*np.nonzero(bad)):
        dist = (gx - x) ** 2 + 6 * (gy - y) ** 2
        near = np.argpartition(dist, min(10, len(dist) - 1))[:10]
        view[y, x] = values[rng.choice(near)]


def gold(tim, mask):
    """The raised gold lettering of the textured name plates, with its drop shadow."""
    tim.px[shift(gfx.grow(mask, 1), 1, 1) & ~mask] = 0
    tim.px[mask] = 2
    tim.px[mask & ~shift(mask, 0, 1)] = 0xb
    tim.px[mask & ~shift(mask, 1, 0)] = 0xb
    tim.px[mask & ~shift(mask, 0, -1)] = 9


# --- the 3 2 1 / Start! / Finished! plates

def plate(tim, box, string, embossed):
    x, y, w, h = box
    inner = (x + 8, y + 7, x + w - 8, y + h - 8)
    ground = 1 if embossed else 3
    tim.fill(inner, ground)
    # strokes also stuck out over the side frames, which are straight lines: put each column's usual index back
    for col in [*range(x + 2, x + 8), *range(x + w - 8, x + w - 4)]:
        column = tim.orig[y + 10:y + h - 10, col]
        tim.px[y + 10:y + h - 10, col] = np.bincount(column).argmax()
    if embossed:  # and over the top frame; this sheet's lines are one colour from end to end
        for row in range(y + 2, y + 7):
            tim.px[row, x + 10:x + w - 10] = np.bincount(tim.orig[row, x + 10:x + w - 10]).argmax()
    iw, ih = inner[2] - inner[0], inner[3] - inner[1]
    mask = fat(string, SHOUT, iw - 6, ih - 6, stroke=0.25 if len(string) > 1 else 0.8,
               spacing=1.5 if len(string) > 1 else 0)
    mask = place(mask, x + w // 2 - 1, y + h // 2 - 1, tim.px.shape)
    wide = gfx.grow(mask, 1)
    if embossed:
        tim.px[shift(wide, 2, 2) & ~mask] = 0
        tim.px[shift(mask, -1, -1) & ~mask] = 3
        tim.px[mask] = 9
        tim.px[mask & ~shift(mask, 1, 1)] = 0xc
        tim.px[mask & ~shift(mask, -1, -1)] = 4
        return
    tim.px[shift(wide, 2, 2) & ~wide] = 0
    tim.px[shift(wide, 1, 1) & ~wide] = 1
    tim.px[wide & ~mask] = 0xc
    # the letters change colour where the frame above them does
    ys, xs = np.nonzero(mask)
    tim.px[ys, xs] = np.where(tim.orig[y + 2, xs] == 4, 4, 2)


@redraw(11, 16, 65)
def countdown(tim, ident):
    pieces = [((0, 128, 64, 64), "3"), ((64, 128, 64, 64), "2"), ((128, 128, 64, 64), "1"),
              ((0, 192, 192, 64), "Start!")]
    if ident == 11:
        pieces.append(((0, 64, 192, 64), "Finished!"))
    for box, string in pieces:
        plate(tim, box, string, ident == 65)


# --- the result sheets

def banner(tim, ox, oy, string):
    """The ribbon banner: its hem repeats every 7 pixels, so the letters are replaced by clean repeats."""
    colours = profile(tim, (ox + 39, oy + 7, ox + 89, oy + 29), range(9, 16))
    for x in range(39, 90):
        tim.px[oy + 2:oy + 32, ox + x] = tim.orig[oy + 2:oy + 32, ox + 32 + (x - 32) % 7]
    wide, gap = (8, 2) if len(string) < 6 else (6, 1)
    mask = place(heavy(string.upper(), wide, 17, gap=gap, space=4), ox + 64, oy + 18, tim.px.shape)
    outline(tim, mask, [3])
    gradient(tim, mask, colours)


def flat(tim, box, string, width, height, cx, cy, rings):
    """A big word standing on the empty sheet: read the original's row colours, clear the box, draw."""
    colours = profile(tim, box, range(2, 13))
    tim.fill(box, 0)
    mask = place(fat(string, SHOUT, width, height, spacing=2), cx, cy, tim.px.shape)
    outline(tim, mask, rings)
    gradient(tim, mask, colours)


def small(tim, string, width, cx, cy):
    """The prompt and its answers in a one-pixel outline, filled with indices that stand off it in every palette."""
    mask = place(fat(string, PLAIN, width, 12, stroke=0.3, spacing=1), cx, cy, tim.px.shape)
    outline(tim, mask, [2])
    gradient(tim, mask, [8, 8, 8, 8, 6, 7])


@redraw(15, 64, 69)
def results(tim, ident):
    banner(tim, 0, 64, "GOAL!")
    tim.fill((128, 64, 204, 81), 0)
    small(tim, "Try again?", 66, 162, 73)  # the original's ink is centred there, too
    tim.fill((180, 81, 256, 98), 0)
    small(tim, "Yes", 27, 196, 89)
    small(tim, "No", 34, 237, 89)
    flat(tim, (0, 112, 112, 145), "Cleared!", 105, 27, 56, 128, [0xe, 0xf])

    if ident == 15:  # one colour, inside its frame
        tim.fill((121, 116, 211, 140), 0)
        cover = fat("Perfect!", SHOUT, 86, 21, cut=60, spacing=2)
        solid = fat("Perfect!", SHOUT, 86, 21, cut=150, spacing=2)
        solid = solid[:cover.shape[0], :cover.shape[1]]
        tim.px[place(cover, 166, 128, tim.px.shape)] = 0xb
        tim.px[place(solid, 166, 128, tim.px.shape)] = 0xd
    elif ident == 64:  # gold on a textured plate
        retexture(tim, (129, 117, 208, 141), (1, 3, 5, 6))
        gold(tim, place(fat("Perfect!", SHOUT, 74, 19, spacing=2), 168, 128, tim.px.shape))
    else:
        flat(tim, (112, 112, 224, 145), "Perfect!", 107, 27, 168, 128, [0xe])

    # "Max HP" / "Max SP": one colour; the + points to the right stay
    for string, y in (("Max HP", 146), ("Max SP", 162)):
        tim.fill((76, y - 1, 169, y + 13), 0)
        mask = fat(string, PLAIN, 84, 12, stroke=0.25, spacing=1)
        h, w = mask.shape
        tim.px[y:y + h, 79:79 + w][mask] = 2


# --- the score sheet

def word(tim, box, letters):
    """A word in the sheet's glossy style: light rim, dark inner edge, bright fill. No index is bright in all of
    the sheet's eight palettes, so the fill is a fine checker of two that between them are."""
    x0, y0, x1, y1 = box
    tim.fill(box, 0)
    mask = place(letters, (x0 + x1) / 2, (y0 + y1) / 2, tim.px.shape)
    outline(tim, mask, [0xf, 8])
    ys, xs = np.nonzero(mask)
    tim.px[ys, xs] = np.where((xs + ys) % 2, 0xc, 6)


@redraw(40)
def score_sheet(tim):
    colours = profile(tim, (48, 18, 200, 30), [i for i in range(1, 16) if i != 8])
    tim.fill((208, 17, 241, 32), 0)
    total = {"T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
             "O": ".###. ##.## ##.## ##.## ##.## ##.## ##.## ##.## ##.## ##.## .###.",
             "A": ".###. ##.## ##.## ##.## ##.## ##### ##.## ##.## ##.## ##.## ##.##",
             "L": "##.. ##.. ##.. ##.. ##.. ##.. ##.. ##.. ##.. #### ####"}
    gap = np.zeros((11, 1), bool)
    mask = place(np.hstack([part for ch in "TOTAL" for part in (gap, glyphs(total[ch]))][1:]), 224, 24, tim.px.shape)
    outline(tim, mask, [8])
    gradient(tim, mask, colours)

    retexture(tim, (8, 108, 88, 129), (1, 3, 5, 6, 0xe))
    gold(tim, place(heavy("SCORE", 10, 17, gap=3), 47, 118, tim.px.shape))

    word(tim, (1, 138, 73, 169), heavy("PERFECT!", 6, 20))
    word(tim, (83, 140, 138, 167), heavy("PERFECT!", 6, 16, gap=1))
    word(tim, (1, 180, 46, 201), tiny("PERFECT!", 11, gap=2))

    tim.fill((37, 80, 68, 93), 0xf)  # inside the small box
    mask = place(tiny("PERFECT!", 9), 52.5, 86.5, tim.px.shape)
    tim.px[mask] = 0xd

    tim.fill((136, 79, 170, 96), 0)
    mask = place(tiny("PERFECT!", 9), 153, 87.5, tim.px.shape)
    outline(tim, mask, [8])
    tim.px[mask] = 0xf


# --- timer and count labels (dark letters on a flat plate)

def label(tim, box, string, width=5):
    x0, y0, x1, y1 = box
    # the tops of the tallest strokes reach one row above the box
    view = tim.px[y0 - 1:y1, x0:x1]
    view[np.isin(view, (1, 2, 3, 4, 5, 6))] = 8
    tim.px[place(heavy(string, width, 8, gap=1), (x0 + x1) / 2, (y0 + y1) / 2, tim.px.shape)] = 1


@redraw(10)
def height_timer(tim):
    label(tim, (32, 214, 64, 222), "TIME", 6)


@redraw(90)
def panel_labels(tim):
    label(tim, (32, 84, 64, 94), "TIME", 6)
    label(tim, (109, 84, 157, 92), "HITS", 6)  # the wrong panels hit so far; hitting a matching one costs strength


@redraw(66)
def clock(tim):
    """The star behind the letters is symmetrical top to bottom."""
    ys, xs = np.nonzero(tim.orig == 1)
    tim.px[ys, xs] = tim.orig[47 - ys, xs]
    mask = place(heavy("TIME", 6, 12), 25, 9, tim.px.shape)
    tim.px[mask] = 1


@redraw(63)
def press_start(tim):
    h, w = tim.px.shape
    tim.px[:] = 0
    tim.put_ramp(0, 0, gfx.line("Press the START button!", PLAIN, 17, w, h, 13), [0, 1, 2])


@redraw(57)
def menu_buttons(tim):
    for k, string in enumerate(("Start", "Rules", "Talk")):
        top = 24 * k
        for x in range(15, 66):  # the button face: a dithered vertical gradient
            tim.px[top + 4:top + 20, x] = tim.orig[top + 4:top + 20, 12 + x % 2]
        mask = place(fat(string, PLAIN, 48, 11, stroke=0.25, spacing=1.5), 40, top + 12, tim.px.shape)
        outline(tim, mask, [9])
        tim.px[mask] = 0xa


@redraw(1214)
def the_end(tim):
    banner(tim, 0, 0, "The End")


@redraw(1227)
def shoulder_buttons(tim):
    # big plates: the rows above and below the letters give the ground under each column
    # only the button's name: the word "Button" does not fit the small plates, and the four match
    for name, y in (("R1", 39), ("L1", 49)):
        for row in range(y, y + 8):  # pale down the middle of the rows where the original is
            middle = tim.orig[row, 132:164]
            tim.px[row, 129:167] = 0xd
            tim.px[row, 132:164] = 0xc if (middle == 0xc).sum() > (middle == 0xd).sum() else 0xd
        tim.px[place(button(name, 8), 148, y + 4, tim.px.shape)] = 0xf
    for name, y in (("R2", 9), ("L2", 17)):
        tim.px[y:y + 6, 162:190] = np.array([0xe, 0xd, 0xc, 0xc, 0xd, 0xe])[:, None]
        tim.px[place(button(name, 6), 176, y + 3, tim.px.shape)] = 0xf
