"""The adulthood certificate (287-292), the Dakki body double poster (348, 432) and the parody soccer manga
(261, 262)."""
import random

import numpy as np
from PIL import Image, ImageDraw

import gfx
from gfx import redraw

HAND = "CaveatBrush-Regular.ttf"
NARROW = "BarlowCondensed-SemiBold.ttf"
SHOUT = "Bangers-Regular.ttf"
FAT = "FugazOne-Regular.ttf"

# --- helpers: all work on an int RGB picture


def lay(img, cover, x, y, colour, rings=()):
    """Coverage with its top left at x, y. rings: (radius, colour) outlines, outermost first."""
    pad = max([r for r, _ in rings], default=0)
    cover = np.pad(np.asarray(cover, int) * (255 if cover.dtype == bool else 1), pad).astype(np.uint8)
    h, w = cover.shape
    x, y = x - pad, y - pad
    view = img[y:y + h, x:x + w]
    for r, c in rings:
        view[:] = gfx.blend(view, gfx.grow(cover, r), c)
    view[:] = gfx.blend(view, cover, colour)


def mid(img, cover, cx, cy, colour, rings=()):
    lay(img, cover, int(round(cx - cover.shape[1] / 2)), int(round(cy - cover.shape[0] / 2)), colour, rings)


def commit(tim, img):
    """Write back only what changed."""
    tim.put_rgb(0, 0, img, mask=(img != tim.rgb().astype(int)).any(2))


def wipe(img, box, where, grow=1, rounds=200):
    """Inpaint the pixels of box (x0, y0, x1, y1) for which where(r, g, b) holds, grown by `grow`."""
    x0, y0, x1, y1 = box
    part = img[y0:y1, x0:x1]
    mask = gfx.grow(where(part[..., 0], part[..., 1], part[..., 2]), grow)
    part[:] = gfx.inpaint(part, mask, rounds)


# A 5-row pixel alphabet for the tiny balloons: no font in fonts/ stays legible this small.
GLYPHS = {
    "A": "010 101 111 101 101", "B": "110 101 110 101 110", "C": "011 100 100 100 011",
    "D": "110 101 101 101 110", "E": "111 100 110 100 111", "F": "111 100 110 100 100",
    "G": "011 100 101 101 011", "H": "101 101 111 101 101", "I": "1 1 1 1 1",
    "J": "001 001 001 101 010", "K": "101 101 110 101 101", "L": "100 100 100 100 111",
    "M": "10001 11011 10101 10001 10001", "N": "1001 1101 1011 1001 1001", "O": "010 101 101 101 010",
    "P": "110 101 110 100 100", "R": "110 101 110 101 101", "S": "011 100 010 001 110",
    "T": "111 010 010 010 010", "U": "101 101 101 101 111", "V": "101 101 101 101 010",
    "W": "10001 10001 10101 10101 01010", "Y": "101 101 010 010 010",
    "!": "1 1 1 0 1", "?": "110 001 010 000 010", ",": "0 0 0 1 1", ".": "0 0 0 0 1", "'": "1 1 0 0 0",
    "-": "00 00 11 00 00", "&": "010 101 010 101 011", ":": "0 1 0 1 0",
    "1": "01 11 01 01 01", "5": "111 100 110 001 110", "(": "01 10 10 10 01", ")": "10 01 01 01 10",
    " ": "00 00 00 00 00",
}


def tiny(string):
    parts = []
    for ch in string:
        parts.append(np.array([[c == "1" for c in row] for row in GLYPHS[ch].split()]))
        parts.append(np.zeros((5, 1), bool))
    return np.concatenate(parts[:-1], 1)


def stack(img, lines, cx, cy, colour, pitch=6):
    top = int(round(cy - (pitch * len(lines) - (pitch - 5)) / 2))
    for n, line in enumerate(lines):
        cover = tiny(line)
        lay(img, cover, int(round(cx - cover.shape[1] / 2)), top + pitch * n, colour)


# --- the certificate

LINES = [  # text, size, centre, seed
    ("As of this very moment,", 21, (160, 86), 3),
    ("you are an adult.", 21, (164, 108), 8),
    ("The end.", 21, (160, 130), 5),
    ("Written by", 19, (112, 152), 11),
    ("Supu Papa", 20, (170, 173), 2),
]


def hand(string, size, seed, scale=4):
    """Clumsy lettering: each letter tilted and dropped a little on its own."""
    rnd = random.Random(seed)
    f = gfx.font(HAND, size * scale)
    canvas = Image.new("L", (int(f.getlength(string)) + size * scale * 4, size * scale * 3))
    x = size * scale
    for ch in string:
        step = f.getlength(ch)
        glyph = Image.new("L", (size * scale * 2, size * scale * 2))
        ImageDraw.Draw(glyph).text((size * scale, size * scale * 3 // 2), ch, 255, f, anchor="ms",
                                   stroke_width=scale // 2)
        glyph = glyph.rotate(rnd.uniform(-9, 9), Image.BICUBIC, center=(size * scale, size * scale))
        at = (int(x + step / 2) - size * scale, int(size * scale * 0.5 + rnd.uniform(-1.2, 1.2) * scale))
        canvas.paste(255, at, glyph)
        x += step + scale * 0.6
    canvas = canvas.crop(canvas.getbbox())
    return np.asarray(canvas.resize((round(canvas.width / scale), round(canvas.height / scale)), Image.BOX))


def certificate(tim, lines):
    """Every page is composed over the blank one (287), so shared lines match; each page has its own palette, so
    the same picture is then written in the nearest colours of that page."""
    img = gfx.load(287).rgb().astype(int)
    brown = lambda r, g, b: (r - b > 70) & (g < 165) & (r > 100)
    wipe(img, (94, 32, 222, 56), brown, grow=2)  # above and inside the sheet apart: its edge stays sharp
    wipe(img, (94, 56, 222, 78), brown, grow=2)
    ink = (184, 112, 48)
    mid(img, hand("Certificate of", 21, 1), 158, 44.5, ink)
    mid(img, hand("Adulthood", 22, 4), 161, 63, ink)
    for string, size, (cx, cy), seed in LINES[:lines]:
        mid(img, hand(string, size, seed), cx, cy, ink)
    commit(tim, img)


@redraw(*range(287, 293))
def adulthood(tim, ident):
    certificate(tim, ident - 287)


# --- the body double poster


def clean_poster(tim):
    """The English poster on 348's picture (324 wide)."""
    img = tim.rgb().astype(int)
    yellow = lambda r, g, b: (g > 110) & (b < 150) & (g - b > 50) | (r + g + b < 260) & (g >= b)
    wipe(img, (137, 28, 192, 46), yellow, grow=2)
    wipe(img, (86, 45, 238, 63), yellow, grow=2)
    wipe(img, (112, 185, 232, 201), yellow, grow=2)
    wipe(img, (137, 200, 241, 215), yellow, grow=2)
    wipe(img, (97, 63, 123, 206), lambda r, g, b: (r < 175) & (g < 130), grow=1)
    # the two pale labels: flat fills
    pill = img[109:199, 85:96]
    pill[gfx.grow((pill[..., 0] > 150) & (pill[..., 1] < 170), 0)] = np.median(pill.reshape(-1, 3), 0)
    band = img[165:178, 124:240]
    blue = gfx.grow(band[..., 2] - band[..., 0] > 30, 1)
    band[blue] = np.median(band[~blue], 0)

    title, edge = (240, 232, 72), [(1, (112, 96, 40))]
    for string, cy in (("1st Empress Dakki", 37), ("Body Double Contest", 54)):
        mid(img, gfx.line(string, NARROW, 17, 148, 18, 14, stroke=0), 164, cy + 1, title, edge)
    for n, string in enumerate(("Why", "don't", "YOU", "become", "Dakki-", "sama's", "double?")):
        mid(img, gfx.fit(string, NARROW, 28, 14, 13), 111.5, 75 + 13 * n, (40, 24, 32), [(1, (248, 190, 192))])
    wait = np.rot90(gfx.fit("I'll be waiting", NARROW, 84, 10, 13), -1)
    mid(img, wait, 90.5, 152, (208, 24, 72))
    mid(img, gfx.fit("Win it all: GO to Choka!!", NARROW, 112, 12, 13), 181, 171.5, (56, 64, 168))
    mid(img, gfx.fit("Date: Yin Calendar, O/O", NARROW, 118, 12, 14), 171, 192.5, title, edge)
    mid(img, gfx.fit("Special stage at Rindo Pass", NARROW, 112, 12, 14), 184, 207, title, edge)
    return img


@redraw(348)
def poster(tim):
    commit(tim, clean_poster(tim))


@redraw(432)
def scrawled_poster(tim):
    """The same poster, scrawled over: 432 is 348 shifted 2 pixels, so what differs is the scribbling."""
    base = gfx.load(348)
    before = base.rgb().astype(int)[:, 2:322]
    after = tim.rgb().astype(int)
    differs = np.abs(after - before).sum(2) > 60
    r, g, b = after[..., 0], after[..., 1], after[..., 2]

    def close(mask):
        grown = gfx.grow(mask, 1)
        return ~gfx.grow(~grown, 1)

    heart = np.zeros(differs.shape, bool)
    heart[60:163, 122:217] = True
    heart = close(heart & differs & (r > 180) & (g < 150) & (b < 150))
    love = np.zeros(differs.shape, bool)
    love[111:178, 80:140] = True
    love[160:212, 118:173] = True
    love = close(love & differs & ~((g > r) & (g > b)) & ~((r > 180) & (g > 180) & (b < 120)))

    poster(base)
    tim.px[:] = base.px[:, 2:322]
    keep = heart | love
    tim.px[keep] = tim.orig[keep]

    img = tim.rgb().astype(int)
    edge = [(1, (248, 248, 248))]
    lovely = gfx.rotate(gfx.text("Lovely", HAND, 27), 5)
    mid(img, lovely, 127, 49, (88, 192, 248), edge)
    y, x = np.mgrid[-1:1.01:2 / 15, -1.25:1.26:2.5 / 17]
    y = -y * 1.1 + 0.15
    mid(img, ((x * x + y * y - 1) ** 3 - x * x * y ** 3 <= 0), 172, 47, (88, 192, 248), edge)
    forever = np.rot90(gfx.text("Dakki-sama 4ever!", HAND, 24, spacing=1), -1)
    mid(img, forever, 228, 112,(248, 240, 48), [(1, (136, 96, 24))])
    best = gfx.rotate(gfx.text("The best!", HAND, 17, spacing=0.5), -14)
    mid(img, best, 104, 202, (64, 136, 24), [(1, (248, 248, 232))])
    commit(tim, img)


# --- the manga cover

PAPER = (248, 248, 248)
BLACK = (16, 16, 16)


def candy(width, stops):
    x = np.linspace(0, 1, len(stops))
    return np.stack([np.interp(np.linspace(0, 1, width), x, [s[c] for s in stops]) for c in range(3)], 1)


def logo(img):
    def old(r, g, b):
        warm = (r > 190) & (b < 90) & (g > 70)
        pink = (r > 150) & (b > 110) & (g < 150)
        violet = (b > 190) & (r > 90) & (r < 190) & (g < 150)
        sky = (b > 200) & (g > 160) & (r < 120)
        navy = (b > 90) & (r < 60) & (g < 80)
        brown = (r > 90) & (r < 200) & (g < 100) & (b < 60)
        return warm | pink | violet | sky | navy | brown
    wipe(img, (98, 159, 228, 214), old, grow=2, rounds=60)

    word = gfx.rotate(gfx.fit("ENNUI", FAT, 118, 40, 48, stretch=0.95), 3)
    h, w = word.shape
    fill = candy(w, [(248, 224, 40), (248, 144, 48), (248, 24, 152), (248, 16, 200), (144, 112, 248)])
    x, y = 162 - w // 2, 184 - h // 2
    pad = np.pad(word, 3)
    view = img[y - 3:y + h + 3, x - 3:x + w + 3]
    view[:] = gfx.blend(view, gfx.grow(pad, 3), PAPER)
    view[:] = gfx.blend(view, gfx.grow(pad, 2), (152, 56, 48))
    inner = img[y:y + h, x:x + w]
    a = word[..., None] / 255
    inner[:] = (inner * (1 - a) + fill[None] * a).round()

    def plate(word, box, ground, ink, rim):
        x0, y0, x1, y1 = box
        img[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = PAPER
        img[y0 - 1:y1 + 1, x0 - 1:x1 + 1] = rim
        img[y0:y1, x0:x1] = ground
        mid(img, gfx.fit(word, FAT, x1 - x0 - 2, y1 - y0 - 2, 24), (x0 + x1) / 2, (y0 + y1) / 2, ink)

    plate("NATIONAL", (99, 162, 147, 174), (48, 184, 240), PAPER, (192, 168, 32))
    plate("ACADEMY", (166, 200, 225, 215), (248, 232, 48), (24, 40, 152), (24, 40, 152))


@redraw(261)
def cover(tim):
    img = tim.rgb().astype(int)

    # the headline: clear the four slanted columns, give the frame back its top line
    mask = Image.new("1", (320, 240))
    draw = ImageDraw.Draw(mask)
    for quad in ([(126, 15), (141, 17), (140, 60), (134, 65)], [(116, 19), (130, 19), (130, 58), (120, 59)],
                 [(101, 22), (115, 21), (117, 53), (112, 54)], [(89, 27), (102, 24), (110, 59), (100, 60)],
                 [(108, 16), (140, 16), (140, 50), (108, 50)]):
        draw.polygon(quad, 1)
    mask = np.asarray(mask) & (np.abs(img - PAPER).sum(2) > 0)
    mask[24:66, 92:100] |= (img[24:66, 92:100].max(2) - img[24:66, 92:100].min(2)) > 110
    frame = img[21, 160:190].copy()
    part = img[22:70, 95:146]
    part[:] = gfx.inpaint(part, mask[22:70, 95:146], 100)
    img[14:21, 92:142] = PAPER
    img[21, 95:142] = np.resize(frame, (47, 3))
    img[22:66, 89:94] = PAPER
    img[22:66, 93:95] = np.resize(img[100:144, 93:95], (44, 2, 3))

    dark = [(1, BLACK)]
    for string, cy, colour in (("GO FOR", 22, (248, 160, 24)), ("THE WIN!", 32, (248, 160, 24)),
                               ("HEARTFUL", 42, (248, 72, 136)), ("SOCCER STORY", 52, (64, 184, 240)),
                               ("STARTS NOW!!", 62, (248, 232, 32))):
        mid(img, gfx.fit(string, NARROW, 56, 10, 13, spacing=0.75), 120, cy, colour, dark)

    # the side line: two columns reading downward, the first on the right; the page grows 4 pixels for them
    img[:, 79:83] = PAPER
    img[56:236, 83:93] = PAPER
    for string, x, y in (("YO! I'M SATORU YUMEKOJI, THE NEW HERO", 87, 62),
                         ("TAKING OVER FROM TAIKOBO. GOOD TO MEET YA!!", 80, 62)):
        col = np.rot90(tiny(string), -1)
        lay(img, col, x, y, BLACK)

    logo(img)

    # episode line and credits
    wipe(img, (112, 215, 228, 227), lambda r, g, b: (r > 190) & (g > 190) & (b > 190) | (r + g + b < 200),
         grow=1, rounds=60)
    mid(img, gfx.fit("No. 1: Rivals, Rivals Everywhere!", NARROW, 134, 10, 13), 164, 221, PAPER, [(1, BLACK)])
    img[228:240, 93:235] = PAPER
    mid(img, gfx.fit("Story: C. Komei    Art: Ryu Shinfujisaki", NARROW, 140, 10, 12), 165, 234, BLACK)
    commit(tim, img)


# --- the manga page


def smooth(img, box):
    """Flat fill of a balloon's lettering with the balloon's own colour."""
    x0, y0, x1, y1 = box
    part = img[y0:y1, x0:x1]
    colour = np.median(part.reshape(-1, 3), 0).astype(int)
    part[np.abs(part - colour).sum(2) > 30] = colour


def bubble(img, box, colour, rim=(48, 40, 40)):
    """A balloon with a wobbly edge."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    y, x = np.mgrid[0:h, 0:w]
    u, v = (x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1
    angle = np.arctan2(v, u)
    shape = (np.abs(u) ** 3.5 + np.abs(v) ** 3.5) ** (1 / 3.5) <= 0.95 + 0.05 * np.cos(11 * angle)
    shape = np.pad(shape, 1)
    view = img[y0 - 1:y1 + 1, x0 - 1:x1 + 1]
    view[gfx.grow(shape, 1)] = rim
    view[shape] = colour


def caption(img, box):
    x0, y0, x1, y1 = box
    img[y0:y1, x0:x1] = BLACK
    img[y0 + 1:y1 - 1, x0 + 1:x1 - 1] = PAPER


def shout(img, string, width, height, angle, cx, cy, colour, rings):
    cover = gfx.rotate(gfx.fit(string, SHOUT, width, height, 40, spacing=1), angle)
    mid(img, cover, cx, cy, colour, rings)


@redraw(262)
def page(tim):
    img = tim.rgb().astype(int)

    # panel 1: the kick
    wipe(img, (112, 53, 148, 90), lambda r, g, b: (b > g + 20) & (np.maximum(r, b) - g > 70), grow=2)
    shout(img, "BOOM", 34, 18, -36, 135, 74, (232, 16, 96), [(2, PAPER), (1, (88, 16, 72))])
    bubble(img, (141, 25, 171, 55), (248, 152, 80))
    stack(img, ["WHAT", "A", "MESS!!"], 156, 40, BLACK, 7)
    bubble(img, (93, 60, 120, 90), (64, 192, 248))
    stack(img, ["ON MY", "FIRST", "DAY,", "TOO!!"], 106.5, 75, BLACK)

    # panel 2: running late
    wipe(img, (184, 25, 202, 34), lambda r, g, b: r + g + b < 330)
    stack(img, ["CHIRP"], 193, 29, BLACK)
    wipe(img, (186, 33, 210, 82), lambda r, g, b: ((r > 180) & (b < 110) & ((g > 180) | (g < 70)))
         | (r > 225) & (g > 225) & (b > 225) | (r + g + b < 150), grow=2, rounds=60)
    for string, cy, colour in (("THE", 47, (224, 16, 32)), ("CLASSIC!", 56, (224, 16, 32)),
                               ("WAKE-UP", 68, (248, 232, 32)), ("OPENING!!", 77, (248, 232, 32))):
        rings = [(2, BLACK), (1, PAPER)] if colour[1] < 100 else [(1, BLACK)]
        mid(img, gfx.fit(string, NARROW, 36, 10, 13), 195, cy, colour, rings)
    bubble(img, (208, 20, 236, 55), (248, 160, 152))
    stack(img, ["OH NO,", "I'M", "LATE!!"], 222, 37.5, BLACK, 7)

    # panel 3: introductions
    caption(img, (92, 105, 126, 141))
    stack(img, ["A HOT-", "BLOODED", "TALE OF", "YOUTH &", "SWEAT!!"], 109, 123, BLACK)
    caption(img, (204, 101, 236, 135))
    stack(img, ["I'M", "SATORU", "YUME-", "KOJI", "(15)"], 220, 118, BLACK)

    # panel 4: the classmate
    wipe(img, (101, 185, 128, 219), lambda r, g, b: r + g + b < 170)
    shout(img, "DOOM", 36, 15, -40, 114, 202, BLACK, [(1, PAPER)])
    bubble(img, (117, 148, 143, 180), (248, 64, 136))
    stack(img, ["HI,", "YUME-", "KOJI!!"], 130, 164, BLACK, 7)

    # panel 5: the new school
    wipe(img, (205, 176, 237, 226), lambda r, g, b: (b > 110) & (r < 130) & (g < 130) & (b - r > 60), grow=2)
    shout(img, "BOOM", 40, 18, -62, 222, 201, (24, 32, 232), [(2, PAPER), (1, (16, 16, 96))])
    caption(img, (146, 148, 187, 187))
    stack(img, ["DAD'S JOB", "MOVED US,", "SO I START", "AT ENNUI", "ACADEMY", "TODAY!"], 166.5, 167.5, BLACK)
    caption(img, (146, 187, 173, 224))
    stack(img, ["IF THIS", "IS DAY", "ONE,", "I'M IN", "FOR IT!"], 159.5, 207.5, BLACK)
    commit(tim, img)
