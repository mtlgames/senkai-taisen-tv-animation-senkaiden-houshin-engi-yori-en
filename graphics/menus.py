"""Battle UI sheets (icons and signs), the battle shouts and the world map's place names."""
import numpy as np

import gfx
from gfx import redraw

NARROW = "BarlowCondensed-SemiBold.ttf"


def bitmap(*rows):
    return np.array([[c == "#" for c in r] for r in rows], bool)


def word(string, font, gap=1):
    """Glyphs of `font` side by side, `gap` empty columns apart."""
    height = len(next(iter(font.values())))
    parts = []
    for ch in string:
        if parts:
            parts.append(np.zeros((height, gap), bool))
        parts.append(np.zeros((height, 2), bool) if ch == " " else bitmap(*font[ch]))
    return np.concatenate(parts, 1)


def stamp(tim, x, y, glyph, fill, shadow, offsets=((0, 1),)):
    """Draw a bool bitmap in index `fill` with its shadow (moved by each (dy, dx)) in index `shadow`."""
    h, w = glyph.shape
    for dy, dx in offsets:
        view = tim.px[y + dy:y + dy + h, x + dx:x + dx + w]
        view[glyph[:view.shape[0], :view.shape[1]]] = shadow
    tim.px[y:y + h, x:x + w][glyph] = fill


# --- the battle UI sheets (the same tiles at the same places on all three)

ELEMENTS = [  # mountain, drop, flame, swirl, person
    ("...........", ".....#.....", "....###....", "....###....", "...#####...", "..######.#.",
     "..#####.###", ".####.#.###", ".###.#####.", "###.#######", "###########"),
    (".....#.....", ".....#.....", "....###....", "....###....", "...#####...", "..#######..",
     ".#########.", ".##.######.", ".##.######.", "..##.####..", "...#####..."),
    ("....#......", "....##.....", "...###...#.", "...###..##.", ".#.####.##.", ".#########.",
     "###########", "####.######", "###...#####", ".##...####.", "..#######.."),
    ("...#####...", ".##.....##.", ".#........#", "#...####..#", "#..#....#.#", "#..#..#.#.#",
     "#..#...##.#", ".#..####..#", ".#.......#.", "..##...##..", "....###...."),
    ("....###....", "....###....", "....###....", "...........", ".#########.", "###.###.###",
     "#...###...#", "....###....", "...##.##...", "...#...#...", "..##...##.."),
]
ELEMENT_INKS = [(5, 2, 6), (8, 2, 9), (11, 2, 12), (14, 2, 15), (5, 2, 6)]  # ground, ink, shadow

GEM = (".........", "..#####..", ".##.#.##.", "#########", ".#.###.#.", "..#.#.#..", "...###...",
       "....#....", ".........")
ROUND = {  # (x, y) of the disc: pictogram
    **{(16 * n, 32): GEM for n in range(5)},
    (80, 32): (  # art: star
        "....#....", "....#....", "...###...", "#########", ".#######.", "..#####..", "..##.##..",
        ".##...##.", ".#.....#."),
    (96, 32): (  # spirit beast: paw
        ".........", "..##.##..", "..##.##..", "##.....##", "##.###.##", "..#####..", ".#######.",
        ".#######.", "..##.##.."),
    (0, 48): (  # shield
        "#########", "####.####", "####.####", "##.....##", "####.####", ".###.###.", ".###.###.",
        "..#####..", "....#...."),
    (16, 48): (  # ring
        "....#....", "...###...", "..#####..", ".##...##.", ".#.....#.", ".#.....#.", ".##...##.",
        "..#####..", "........."),
    (32, 48): (  # ability: up arrow
        "....#....", "...###...", "..#####..", ".#######.", "#########", "...###...", "...###...",
        "...###...", "...###..."),
    (48, 48): (  # weapon: sword
        ".......##", "......###", ".....###.", "....###..", "#..###...", ".####....", "..##.....",
        ".####....", "##..#...."),
    (64, 48): (  # technique: fist
        "..##.##..", ".#.##.##.", ".#.##.##.", ".########", "##.....##", "##.######", ".#######.",
        "..#####..", "..#####.."),
}
DIGITS = {
    "1": ("..##..", ".###..", "..##..", "..##..", "..##..", "..##..", "..##..", "######"),
    "2": (".####.", "##..##", "....##", "...##.", "..##..", ".##...", "##....", "######"),
    "3": ("#####.", "....##", "....##", ".####.", "....##", "....##", "....##", "#####."),
}
LETTERS = {  # 9 rows, for HP and SP
    "H": ("#...#", "#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", "#...#"),
    "S": (".####", "#....", "#....", "#....", ".###.", "....#", "....#", "....#", "####."),
    "P": ("####.", "#...#", "#...#", "#...#", "####.", "#....", "#....", "#....", "#...."),
}
STATS = {  # 9 rows, for Atk and Def
    "A": (".##.", "#..#", "#..#", "#..#", "####", "#..#", "#..#", "#..#", "#..#"),
    "t": (".#.", ".#.", "###", ".#.", ".#.", ".#.", ".#.", ".#.", "..#"),
    "k": ("#..", "#..", "#..", "#.#", "#.#", "##.", "#.#", "#.#", "#.#"),
    "D": ("##.", "#.#", "#.#", "#.#", "#.#", "#.#", "#.#", "#.#", "##."),
    "e": ("....", "....", "....", ".##.", "#..#", "####", "#...", "#...", ".###"),
    "f": (".##", "#..", "#..", "###", "#..", "#..", "#..", "#..", "#.."),
}


def blank_disc(tim, x, y):
    """The round icon's disc without its character: the middle is filled from the shading around it
    (in these tiles the palette index runs with brightness)."""
    tile = tim.px[y:y + 16, x:x + 16]
    yy, xx = np.mgrid[:16, :16]
    mask = (yy >= 3) & (yy <= 13) & (xx >= 3) & (xx <= 13) & ((yy - 8) ** 2 + (xx - 8) ** 2 <= 36)
    mask |= ((tile == 15) | (tile == 1)) & (yy >= 3) & (yy <= 12) & (xx >= 2) & (xx <= 13)
    ground = np.repeat(tile[..., None].astype(int), 3, 2)
    tile[mask] = gfx.inpaint(ground, mask, 60)[..., 0][mask]


@redraw(1086, 1088, 1148)
def battle_ui(tim, ident):
    for n, (rows, (ground, ink, shadow)) in enumerate(zip(ELEMENTS, ELEMENT_INKS)):
        x = 16 * n
        tim.fill((x + 2, 18, x + 14, 30), ground)
        stamp(tim, x + 2, 18, bitmap(*rows), ink, shadow)

    for (x, y), rows in ROUND.items():
        blank_disc(tim, x, y)
        stamp(tim, x + 3, y + 3, bitmap(*rows), 15, 1, ((0, 1), (1, 0), (1, 1)))

    # 1 2 3: the disc is shaded row by row, so each row's character is painted over with that row's colour
    discs = [tim.orig[48:64, x:x + 16] for x in (80, 96, 112)]
    for y in range(3, 14):
        row = np.concatenate([d[y, 4:12] for d in discs])
        tone = np.bincount(row[(row >= 7) & (row <= 11)], minlength=16).argmax()
        for x in (80, 96, 112):
            view = tim.px[48 + y, x + 4:x + 13]
            view[(view == 2) | (view == 6)] = tone
    for x, digit in zip((80, 96, 112), "123"):
        stamp(tim, x + 5, 52, bitmap(*DIGITS[digit]), 2, 6, ((0, 1), (1, 1)))

    for y, string, ground, shadow in ((32, "HP", 7, 5), (48, "SP", 11, 9)):
        tim.fill((130, y + 2, 142, y + 14), ground)
        stamp(tim, 130, y + 3, word(string, LETTERS), 2, shadow)

    for y, string, ground, shadow in ((72, "Atk", 5, 7), (88, "Def", 11, 9)):
        tim.fill((242, y + 2, 255, y + 14), ground)
        glyph = word(string, STATS)
        stamp(tim, 242 + (13 - glyph.shape[1]) // 2, y + 3, glyph, 2, shadow)


# --- battle shouts, in the lettering of MISS! above them

SHOUT = {  # 10 rows
    "G": (".####", "#####", "##...", "##...", "##.##", "##.##", "##..#", "##..#", "#####", ".####"),
    "U": ("##.##",) * 8 + ("#####", ".###."),
    "A": (".###.", "#####", "##.##", "##.##", "##.##", "#####", "#####", "##.##", "##.##", "##.##"),
    "R": ("####.", "#####", "##.##", "##.##", "#####", "####.", "##.#.", "##.##", "##.##", "##.##"),
    "D": ("####.", "#####", "##.##", "##.##", "##.##", "##.##", "##.##", "##.##", "#####", "####."),
    "!": ("##", "##", "##", "##", "##", "##", "..", "..", "##", "##"),
}
SMALL = {  # the same, one column narrower, so the longer word fits
    "S": (".###", "####", "#...", "#...", "###.", ".###", "...#", "...#", "####", "###."),
    "T": ("####", "####") + (".##.",) * 8,
    "U": ("#..#",) * 8 + ("####", ".##."),
    "N": ("#..#", "#..#", "##.#", "##.#", "##.#", "#.##", "#.##", "#.##", "#..#", "#..#"),
    "E": ("####", "####", "#...", "#...", "###.", "###.", "#...", "#...", "####", "####"),
    "D": ("###.", "####") + ("#..#",) * 6 + ("####", "###."),
    "!": SHOUT["!"],
}


@redraw(1087)
def shouts(tim):
    tim.fill((198, 12, 243, 36), 0)
    for top, glyph, ramp in ((12, word("GUARD!", SHOUT), (11, 12, 13, 14, 15)),
                             (24, word("STUNNED!!", SMALL), (6, 7, 8, 9, 10))):
        w = glyph.shape[1]
        cover = gfx.centre(glyph, w + 2, 12)
        x = 221 - (w + 2) // 2
        view = tim.px[top:top + 12, x:x + w + 2]
        view[gfx.grow(cover, 1)] = 4
        tone = np.repeat(np.array((0,) + tuple(np.repeat(ramp, 2)) + (0,))[:, None], w + 2, 1)
        view[cover] = tone[cover]


# --- the battle preparation signs

@redraw(1147)
def signs(tim):
    ramp = [15, 14, 13, 12, 11, 10]
    for (x0, y0, x1, y1), string in (((27, 6, 85, 18), "Battle Preparation"), ((7, 30, 73, 42), "Change Equipment"),
                                     ((118, 22, 186, 34), "Enemy Skills"), ((118, 46, 186, 58), "Start Battle")):
        tim.fill((6 if x0 == 7 else x0, y0, 74 if x1 == 73 else x1, y1), 15)  # the narrower sign keeps a margin
        w, h = x1 - x0, y1 - y0
        for size in range(14, 8, -1):
            cover = gfx.text(string, NARROW, size, spacing=0.4)
            if cover.shape[0] <= h and cover.shape[1] * 0.8 <= w:
                break
        if cover.shape[1] > w:
            cover = gfx.text(string, NARROW, size, spacing=0.4, stretch=w / cover.shape[1])
        cover = gfx.centre(cover[:h, :w], w, h)
        cover = np.clip(cover.astype(float) * 1.3, 0, 255)
        tim.put_ramp(x0, y0, cover, ramp, mask=cover > 25)


# --- world map plaques: 16 x 40 each, the name read from the top down

TINY = {  # 5 rows and one for descenders
    "C": (".###", "#...", "#...", "#...", ".###", "...."),
    "I": ("###", ".#.", ".#.", ".#.", "###", "..."),
    "K": ("#..#", "#.#.", "##..", "#.#.", "#..#", "...."),
    "M": ("#...#", "##.##", "#.#.#", "#...#", "#...#", "....."),
    "P": ("###.", "#..#", "###.", "#...", "#...", "...."),
    "R": ("###.", "#..#", "###.", "#.#.", "#..#", "...."),
    "S": (".###", "#...", ".##.", "...#", "###.", "...."),
    "V": ("#...#", "#...#", ".#.#.", ".#.#.", "..#..", "....."),
    "a": ("....", ".##.", "..##", "#.##", ".#.#", "...."),
    "c": ("...", ".##", "#..", "#..", ".##", "..."),
    "d": ("...#", ".###", "#..#", "#..#", ".###", "...."),
    "e": ("....", ".##.", "####", "#...", ".###", "...."),
    "g": ("....", ".###", "#..#", ".###", "...#", ".##."),
    "h": ("#...", "###.", "#..#", "#..#", "#..#", "...."),
    "i": ("#", ".", "#", "#", "#", "."),
    "k": ("#...", "#..#", "#.#.", "##..", "#.##", "...."),
    "l": ("#", "#", "#", "#", "#", "."),
    "n": ("....", "###.", "#..#", "#..#", "#..#", "...."),
    "o": ("....", ".##.", "#..#", "#..#", ".##.", "...."),
    "r": ("...", "#.#", "##.", "#..", "#..", "..."),
    "s": ("...", ".##", "##.", "..#", "##.", "..."),
    "t": (".#.", "###", ".#.", ".#.", "..#", "..."),
    "u": ("....", "#..#", "#..#", "#..#", ".###", "...."),
    "y": ("....", "#..#", "#..#", ".###", "...#", ".##."),
}
PLACES = ["Choka", "Kyo\nVillage", "Chinto\nPass", "Rindo\nPass", "Kaihai\nPass", "Rakan\nVillage", "Suiren\nVillage",
          "Senun\nPass", "Menchi\nCastle", "Kingo\nIsland", "Shisui\nPass", "Seiki"]


@redraw(643)
def plaques(tim):
    for n, name in enumerate(PLACES):
        x, y = 16 * (n % 7) + 2, 40 * (n // 7) + 2
        paper = tim.rgb()[y:y + 36, x:x + 12].astype(float)
        light = paper @ (0.3, 0.6, 0.1)
        ink = gfx.grow(light < np.percentile(light, 75) - 14, 1)
        clean = gfx.inpaint(paper, ink, 12)
        # the parchment's grain, taken from what was never under a letter
        spare = (paper - clean.mean((0, 1)))[~ink]
        grain = spare[np.random.default_rng(n).integers(len(spare), size=ink.sum())]
        clean = clean.astype(float)
        clean[ink] += grain * 0.4
        page = np.zeros((12, 36), np.uint8)  # the plaque on its side, then turned a quarter clockwise
        if "\n" in name:
            for row, part in enumerate(name.split("\n")):
                glyph = word(part, TINY)
                left = (36 - glyph.shape[1]) // 2
                page[6 * row:6 * row + 6, left:left + glyph.shape[1]] = glyph * 255
        else:
            page = gfx.centre(np.minimum(gfx.fit(name, NARROW, 34, 11, spacing=1) * 1.25, 255).astype(np.uint8),
                              36, 12)
        tim.put_rgb(x, y, gfx.blend(clean, np.rot90(page, -1), (24, 12, 0)))


# --- the name carved on the floating rock of the world map

@redraw(642)
def rock(tim):
    x0, y0, x1, y1 = 586, 74, 597, 107
    rgb = tim.rgb()[y0:y1, x0:x1].astype(float)
    light = rgb @ (0.3, 0.6, 0.1)
    old = np.zeros(light.shape, bool)
    old[4:22, 1:10] = True
    old &= light < np.median(light[old]) - 6
    clean = gfx.inpaint(rgb, gfx.grow(old, 1, False), 8).astype(float)
    narrow = dict(TINY, K=("#.#", "##.", "##.", "##.", "#.#", "..."), o=("...", "###", "#.#", "#.#", "###", "..."),
                  n=("...", "##.", "#.#", "#.#", "#.#", "..."), g=("...", "###", "#.#", "###", "..#", "##."))
    glyph = word("Kongrong", narrow)
    page = np.zeros((11, 33), np.uint8)
    left = (33 - glyph.shape[1]) // 2
    page[3:9, left:left + glyph.shape[1]] = glyph * 255
    carve = np.rot90(page, -1)
    lit = np.roll(carve, (1, 1), (0, 1))
    out = gfx.blend(clean, lit * 0.3, (200, 168, 104))
    out = gfx.blend(out, carve * 0.95, (32, 16, 0))
    touched = gfx.grow(old, 1, False) | (carve > 0) | (lit > 0)
    tim.put_rgb(x0, y0, out, mask=touched)
