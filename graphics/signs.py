"""Signs in backgrounds, sound words beside portraits, name tags, the robots' words and Ba Gen's bag.

All coordinates are pixels of the original image. A sign's face is four corners: top left, top right, bottom right,
bottom left."""
import numpy as np
from PIL import Image, ImageDraw

import gfx
from gfx import redraw

NARROW = "BarlowCondensed-SemiBold.ttf"
BRUSH = "KaushanScript-Regular.ttf"
INK = "YujiBoku-Regular.ttf"
SHOUT = "Bangers-Regular.ttf"
MOCHI = "Fondamento-Regular.ttf"
HAND = "PermanentMarker-Regular.ttf"
SCALE = 8


# --- helpers

def inside(tim, quad):
    """Bool mask of the pixels whose centre is inside the polygon."""
    h, w = tim.px.shape
    im = Image.new("L", (w * 4, h * 4))
    ImageDraw.Draw(im).polygon([(x * 4, y * 4) for x, y in quad], fill=255)
    return np.asarray(im.resize((w, h), Image.BOX)) >= 128


def lum(rgb):
    return rgb[..., 0] * 0.3 + rgb[..., 1] * 0.6 + rgb[..., 2] * 0.1


def warp(tim, flat, quad):
    """A coverage picture stretched onto the four corners, as coverage of the whole image."""
    h, w = tim.px.shape
    fh, fw = flat.shape
    rows, values = [], []
    for (x, y), (u, v) in zip(quad, ((0, 0), (fw, 0), (fw, fh), (0, fh))):
        x, y = x * SCALE, y * SCALE
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        values += [u, v]
    coefficients = np.linalg.solve(np.array(rows, float), np.array(values, float))
    im = Image.fromarray(np.asarray(flat, np.uint8)).transform(
        (w * SCALE, h * SCALE), Image.PERSPECTIVE, tuple(coefficients), Image.BICUBIC)
    return np.asarray(im.resize((w, h), Image.BOX))


def word(tim, string, quad, font=NARROW, stroke=0, widen=1.3, spacing=0, bold=1.0):
    """The string filling the quad's height and, narrowed if need be, its width. stroke thickens (pixels of a 60 px
    letter); widen is the most a short word is stretched; bold < 1 darkens the soft edges."""
    q = np.array(quad, float)
    width = (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2
    height = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2
    ink = gfx.text(string, font, 60, stroke=stroke, spacing=spacing, scale=2)
    fw, fh = round(width * SCALE), round(height * SCALE)
    used = min(fw, round(ink.shape[1] * fh / ink.shape[0] * widen))
    flat = np.zeros((fh, fw), np.uint8)
    flat[:, (fw - used) // 2:(fw - used) // 2 + used] = np.asarray(
        Image.fromarray(ink).resize((used, fh), Image.LANCZOS))
    cover = warp(tim, flat, quad) / 255.0
    return (cover ** bold * 255).round().astype(np.uint8)


def down(quad):
    """The corners for a word that runs down a sign, turned a quarter clockwise."""
    tl, tr, br, bl = quad
    return tr, br, bl, tl


def along(start, end, height):
    """The corners of a strip from start to end, `height` across: the word reads from start to end."""
    a, b = np.array(start, float), np.array(end, float)
    d = (b - a) / np.linalg.norm(b - a)
    up = np.array((d[1], -d[0])) * height / 2
    return [tuple(a + up), tuple(b + up), tuple(b - up), tuple(a - up)]


def plane(rgb, region, letters):
    """rgb with the letters of a sign's face replaced by the face's own colour gradient."""
    known = region & ~letters
    ys, xs = np.nonzero(known)
    a = np.stack([np.ones(len(xs)), xs, ys], 1)
    coefficients = np.linalg.lstsq(a, rgb[known].astype(float), rcond=None)[0]
    out = rgb.copy()
    ys, xs = np.nonzero(letters)
    out[letters] = (np.stack([np.ones(len(xs)), xs, ys], 1) @ coefficients).round().clip(0, 255)
    return out


def smooth(rgb, letters, rounds=300):
    """gfx.inpaint on the letters' surroundings only."""
    ys, xs = np.nonzero(letters)
    y0, x0 = max(ys.min() - 4, 0), max(xs.min() - 4, 0)
    y1, x1 = ys.max() + 5, xs.max() + 5
    out = rgb.copy()
    out[y0:y1, x0:x1] = gfx.inpaint(rgb[y0:y1, x0:x1], letters[y0:y1, x0:x1], rounds)
    return out


def spread(rgb, letters):
    """rgb with the masked pixels taking a neighbour's colour, ring by ring from outside (for flat cel art)."""
    out, known = rgb.copy(), ~letters
    while not known.all():
        for axis, step in ((1, 1), (0, 1), (1, -1), (0, -1)):
            take = ~known & np.roll(known, step, axis)
            out[take] = np.roll(out, step, axis)[take]
            known = known | take
    return out


def lay(tim, rgb, cleaned, *inks):
    """Write the cleaned pixels with each (coverage, colour) over them; nothing else is touched."""
    touched = cleaned.copy()
    for cover, colour in inks:
        rgb = gfx.blend(rgb, cover, colour)
        touched |= cover > 24
    tim.put_rgb(0, 0, rgb, mask=touched)


def face(tim, quad, limit):
    """A flat sign: (cleaned picture, mask of what was cleaned); letters are what is darker than `limit`
    below the face's usual brightness."""
    rgb = tim.rgb().astype(int)
    region = inside(tim, quad)
    light = lum(rgb)
    usual = np.percentile(light[region], 75)
    letters = region & (light < usual - limit)
    letters = gfx.grow(letters, 1) & region
    return plane(rgb, region, letters), letters


# --- gate and palace plaques, the medicine shop

@redraw(126)
def choka(tim):
    board = [(155, 59), (167, 59), (167, 89), (155, 89)]
    rgb, cleaned = face(tim, board, 14)
    cover = word(tim, "Choka", down([(156.3, 60.5), (166, 60.5), (166, 87.5), (156.3, 87.5)]), bold=0.8)
    lay(tim, rgb, cleaned, (cover, (30, 30, 34)))


@redraw(153)
def palace(tim):
    board = [(154, 65), (162.5, 65), (162.5, 85), (154, 85)]
    rgb, cleaned = face(tim, board, 14)
    cover = word(tim, "Palace", down([(154.6, 65.2), (162, 65.2), (162, 84.8), (154.6, 84.8)]), bold=0.7)
    lay(tim, rgb, cleaned, (cover, (20, 20, 24)))


@redraw(208)
def medicine(tim):
    board = [(108, 0), (213, 0), (211, 21), (111, 21)]
    rgb, cleaned = face(tim, board, 14)
    cover = word(tim, "Medicine", [(122, 1), (200, 1), (199, 19), (123, 19)], BRUSH, bold=0.9)
    # the big jar's label: 佛(手), Buddha's hand citron; the lid of the next jar hides the second character
    label = [(284.2, 172.5), (302.5, 175), (302.5, 194), (297, 194), (284.2, 191)]
    region = inside(tim, label)
    light = lum(rgb)
    letters = gfx.grow(region & (light < np.percentile(light[region], 70) - 12), 1) & region
    rgb = plane(rgb, region, letters)
    citron = word(tim, "Citron", [(284.6, 176), (302, 178.4), (302, 188.4), (284.6, 186)], bold=0.7)
    lay(tim, rgb, cleaned | letters, (cover, (28, 24, 28)), (citron, (70, 66, 66)))


@redraw(205)
def street(tim):
    """The street outside it: 薬 on the hanging sign, 餅 on the food seller's plaque."""
    board = [(587.5, 56), (600.5, 56), (600.5, 98), (587.5, 98)]
    rgb, cleaned = face(tim, board, 10)
    cover = word(tim, "Medicine", down([(588.5, 58), (599.5, 58), (599.5, 96), (588.5, 96)]), bold=0.7)
    plaque = [(338.5, 67.5), (366, 60.5), (367.5, 72.5), (340, 78.5)]
    region = inside(tim, plaque)
    light = lum(rgb)
    letters = gfx.grow(region & (light < np.percentile(light[region], 70) - 14), 1) & region
    rgb = plane(rgb, region, letters)
    food = word(tim, "Food", [(341, 68), (364, 62.2), (365.2, 71.8), (342.2, 77)], bold=0.7)
    lay(tim, rgb, cleaned | letters, (cover, (10, 14, 18)), (food, (46, 8, 14)))


# --- the market stalls

@redraw(168)
def stalls(tim):
    rgb = tim.rgb().astype(int)
    light = lum(rgb)
    cleaned = np.zeros(tim.px.shape, bool)
    for board, limit in (([(91, 78), (116, 89.5), (114.5, 103.5), (89, 96.5)], 14),
                         ([(150.5, 93), (173, 93), (173, 101.5), (150.5, 101.5)], 14),
                         ([(223, 99.5), (233, 97.5), (243.5, 130), (232.5, 135)], 12),
                         ([(249.5, 76), (288.5, 68.5), (288.5, 82), (249.5, 88)], 12)):
        region = inside(tim, board)
        letters = region & (light < np.percentile(light[region], 70) - limit)
        letters = gfx.grow(letters, 1) & region
        rgb = plane(rgb, region, letters)
        cleaned |= letters
    grain = word(tim, "Grain", [(91.5, 79), (115.5, 90), (114, 102), (89.8, 94.5)], bold=0.8)
    pottery = word(tim, "Pottery", [(151, 93.3), (173, 93.3), (173, 101.5), (151, 101.5)], bold=0.7)
    sale = word(tim, "Sale", down([(223, 100), (233.5, 98), (243, 129), (233, 133)]), bold=0.8)
    welcome = word(tim, "Welcome Hall", [(250.5, 77), (287.5, 70), (287.5, 80.5), (250.5, 86.5)], bold=0.75)
    lay(tim, rgb, cleaned, (grain, (60, 8, 20)), (pottery, (50, 48, 60)), (sale, (60, 8, 20)),
        (welcome, (40, 40, 56)))


# --- the bun seller's banner

@redraw(169, 349)
def donmuraya(tim, ident):
    rgb = tim.rgb().astype(int)
    h, w = tim.px.shape
    y, x = np.mgrid[0:h, 0:w]
    shoulder = np.interp(x, (220, 240, 254, 267, 276), (101, 108, 117, 128, 139))  # the top of his outline
    banner = ((x > 251.8 - 0.371 * (y - 19.3) + 2) & (x < 320 - 0.371 * (y - 17.7) - 1.5)
              & (y < shoulder - 0.5) & ~((x < 262) & (y < 17)))
    letters = banner & ((rgb[..., 0] - rgb[..., 2] < 100) | (rgb[..., 0] < 150))
    letters &= ~((x < 268) & (y < 45) & (rgb[..., 0] > 190))
    letters = gfx.grow(letters, 2) & banner
    # filled from the banner alone, or the black of his outline bleeds into it
    rgb[letters] = smooth(rgb, letters | ~banner, 200)[letters]
    cover = word(tim, "Donmuraya", along((292.5, 5), (252.5, 113), 42), INK, stroke=3, widen=1.2)
    # the gloss that lies over the banner's top
    gloss = np.clip(1 - np.hypot((x - 275) / 1.3, y - 20) / 30, 0, 1)[..., None]
    lay(tim, rgb, letters, (cover, np.array((10, 9, 9)) + gloss * (120, 118, 116)))


# --- Sankado, the tunnel

@redraw(334)
def sankado(tim):
    rgb = tim.rgb().astype(int)
    board = [(68.3, 39), (92.5, 49.5), (91.5, 57), (66.8, 52)]
    region = inside(tim, board)
    light = lum(rgb)
    pale = region & (light > np.percentile(light[region], 75))
    rgb[region] = (np.median(rgb[pale], 0) * 1.15).clip(0, 255)
    cover = word(tim, "Sankado", [(68.6, 39.4), (92.8, 49.8), (91.9, 56.8), (67.2, 51.4)])
    lay(tim, rgb, region, (cover, (10, 8, 8)))


@redraw(343)
def tunnel(tim):
    rgb = tim.rgb().astype(int)
    light = lum(rgb)
    red = rgb[..., 0] - rgb[..., 1]
    cleaned = np.zeros(tim.px.shape, bool)
    for board, limit in (([(153, 47), (259, 46), (259, 68), (153, 68)], 30),
                         ([(38, 143), (49, 143), (49, 181), (38, 181)], 22),
                         ([(107, 125), (125.5, 125), (125.5, 171.5), (107, 171.5)], 22),
                         ([(256.5, 150), (293.5, 150), (293.5, 163), (256.5, 163)], 18)):
        region = inside(tim, board)
        letters = region & ((light < np.percentile(light[region], 75) - limit) | (red > 40))
        letters = gfx.grow(letters, 1) & region
        rgb = plane(rgb, region, letters)
        cleaned |= letters
    black, scarlet = (16, 16, 18), (150, 28, 36)
    banner = word(tim, "Now open! Suiren Cave", [(155, 48.5), (257, 48), (257, 66), (155, 66.5)], bold=0.8,
                  widen=1.1)
    split = np.zeros_like(banner)
    columns = np.nonzero(banner.max(0) > 40)[0]
    # the gap between "Now open!" and "Suiren": the widest one in the left half
    gaps = [(b - a, (a + b) // 2) for a, b in zip(columns, columns[1:]) if b - a > 1 and 180 < a < 205]
    cut = max(gaps)[1]
    split[:, :cut] = banner[:, :cut]
    rest = banner - split
    # Fondamento where an M must not close into an H
    stall = word(tim, "Doko Mochi", down([(39, 144), (48.5, 144), (48.5, 180), (39, 180)]), MOCHI, stroke=1,
                 bold=0.8)
    own = word(tim, "Sankado's own", down([(117.5, 126), (124.8, 126), (124.8, 171), (117.5, 171)]), bold=0.65)
    doko = word(tim, "Doko Mochi", down([(107.8, 126), (116.4, 126), (116.4, 171), (107.8, 171)]), MOCHI, stroke=1,
                bold=0.8)
    post = word(tim, "Suiren 8km", [(257.5, 151.5), (292.5, 151.5), (292.5, 162), (257.5, 162)], bold=0.7)
    lay(tim, rgb, cleaned, (split, scarlet), (rest, black), (stall, black), (own, black), (doko, black),
        (post, (8, 12, 6)))


# --- the pillar and the stone

@redraw(14)
def skystone(tim):
    """4-bit: 13 is the plaque, 14 the letters, 5 their soft edge."""
    box = np.zeros(tim.px.shape, bool)
    box[49:80, 32:45] = True
    tim.px[box & np.isin(tim.px, (14, 5))] = 13
    cover = word(tim, "Skystone", down([(33.5, 49), (43, 49), (43, 84), (33.5, 84)]), bold=0.8)
    ink = cover > 60
    tim.px[ink] = np.where(cover[ink] > 140, 14, 5)


@redraw(1230)
def kongrong(tim):
    rgb = tim.rgb().astype(int)
    light = lum(rgb)
    stone = inside(tim, [(116, 32), (206, 32), (222, 100), (231, 150), (233, 192), (91, 192), (91, 150), (105, 80)])
    # the grooves and their lit edges against the face's own brightness, row by row
    level = np.zeros_like(light)
    for y in range(tim.px.shape[0]):
        if stone[y].any():
            level[y] = np.median(light[max(y - 12, 0):y + 13][stone[max(y - 12, 0):y + 13]])
    letters = stone & ((light < level - 8) | (light > level + 12))
    letters = gfx.grow(letters, 2) & stone
    rgb = smooth(rgb, letters, 60)
    grain = np.random.default_rng(1230).normal(0, 1.6, tim.px.shape)
    rgb[letters] = (rgb[letters] + grain[letters][:, None]).round().clip(0, 255)
    cover = word(tim, "Kongrong", down([(131, 24), (191, 24), (191, 188), (131, 188)]), NARROW, stroke=1,
                 widen=1.25)
    lit = np.zeros_like(cover)
    lit[1:, 1:] = cover[:-1, :-1]
    lit = np.where(cover > 128, 0, lit)
    lay(tim, rgb, letters, (lit, (100, 90, 84)), (cover, (13, 14, 17)))


# --- sound words

def lettering(tim, string, font, centre, height, angle, width=None, stroke=0):
    """A word `height` tall (ascenders to descenders) centred on a point, turned counter-clockwise by angle."""
    ink = gfx.text(string, font, 60, stroke=stroke, scale=2)
    w = width or ink.shape[1] * height / ink.shape[0]
    a = np.radians(angle)
    d, up = np.array((np.cos(a), -np.sin(a))), np.array((-np.sin(a), -np.cos(a)))
    c = np.array(centre, float)
    quad = [c - d * w / 2 + up * height / 2, c + d * w / 2 + up * height / 2,
            c + d * w / 2 - up * height / 2, c - d * w / 2 - up * height / 2]
    return word(tim, string, [tuple(p) for p in quad], font, stroke=stroke)


def shifted(cover, by):
    out = np.zeros_like(cover)
    out[by:, by:] = cover[:-by, :-by]
    return out


@redraw(197)
def whoosh(tim):
    rgb = tim.rgb().astype(int)
    old = np.zeros(tim.px.shape, bool)
    old[12:62, 126:198] = True
    old &= lum(rgb) > 12
    old = gfx.grow(old, 1)
    rgb = smooth(rgb, old)
    cover = lettering(tim, "Whoosh", BRUSH, (162, 36), 29, -18, width=82, stroke=1)
    # four levels of edge: one copy of this picture sits in an archive with no room to spare
    cover = (cover.astype(int) + 42) // 85 * 85
    lay(tim, rgb, old, (cover, (240, 240, 240)))


@redraw(431)
def itch(tim):
    rgb = tim.rgb().astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    box = np.zeros(tim.px.shape, bool)
    box[26:106, 222:304] = True
    old = box & (((r > 60) & (g > 30) & (g > b + 15)) | (b > r + 12))
    old = gfx.grow(old, 1) & box
    rgb[old] = 0
    cover = np.maximum(lettering(tim, "Itch", SHOUT, (248, 49), 24, 10, width=46),
                       lettering(tim, "itch", SHOUT, (276, 82), 24, 10, width=44))
    lay(tim, rgb, old, (shifted(cover, 2), (8, 8, 56)), (cover, (222, 96, 0)))


@redraw(457)
def pssh(tim):
    rgb = tim.rgb().astype(int)
    # the column of kana, clear of the tips of his hair
    box = inside(tim, [(250, 51), (286, 51), (286, 80), (265, 153), (232, 153), (232, 138), (247, 100), (250, 60)])
    old = box & (rgb[..., 0] > 16) & (rgb[..., 1] < 60)
    old = gfx.grow(old, 1) & box
    rgb[old] = 0
    cover = word(tim, "Pssshhh", along((273, 56), (246, 148), 22), HAND, stroke=1)
    lay(tim, rgb, old, (cover, (128, 8, 24)))


@redraw(460)
def lolly(tim):
    rgb = tim.rgb().astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    boxes = np.zeros(tim.px.shape, bool)
    boxes[32:70, 38:90] = True
    boxes[160:200, 240:296] = True
    blue = boxes & (r < 60) & (g > 110) & (b > 170)
    shadow = np.zeros_like(blue)
    for dy in range(0, 5):
        for dx in range(0, 5):
            shadow[dy:, dx:] |= blue[:blue.shape[0] - dy, :blue.shape[1] - dx]
    old = gfx.grow(blue, 1) | (shadow & (lum(rgb) < 30))
    rgb = spread(rgb, old)  # flat cel colours; a smooth fill would not fit back into the archive
    cover = np.maximum(lettering(tim, "Lolly", SHOUT, (65, 49), 27, 13, width=50, stroke=1),
                       lettering(tim, "Lolly", SHOUT, (267, 180), 27, -20, width=52, stroke=1))
    cover = np.where(cover > 110, 255, 0)  # hard edges, as the kana had
    dark = shifted(gfx.grow(cover, 1), 1)
    lay(tim, rgb, old, (dark, (8, 8, 8)), (cover, (0, 160, 216)))


# --- Ryogaku's name tag (the same tag in three poses)

# left and right edge of the tag at y = 204 and at the bottom of the picture
TAGS = {437: (192.8, 218.2, 195.5, 221.5), 439: (189, 214.5, 193, 220), 441: (189.5, 216.5, 192, 221)}


@redraw(*TAGS)
def name_tag(tim, ident):
    l0, r0, l1, r1 = TAGS[ident]
    rgb = tim.rgb().astype(int)
    region = inside(tim, [(l0 + 1.5, 204), (r0 - 2, 204), (r1 - 2, 240), (l1 + 1.5, 240)])
    old = region & (lum(rgb) < 185)
    old = gfx.grow(old, 1) & region
    rgb = smooth(rgb, old)
    cover = word(tim, "Ryogaku", along(((l0 + r0) / 2, 204.3), ((l1 + r1) / 2, 239.8), 15), bold=0.75)
    lay(tim, rgb, old, (cover, (14, 14, 16)))


# --- the four robots

@redraw(438)
def robots(tim):
    rgb = tim.rgb().astype(int)
    # belly lettering: dark, not the blue of the fins
    dark = (lum(rgb) < 190) & (rgb[..., 2] - rgb[..., 0] < 40)
    old = np.zeros(tim.px.shape, bool)
    for patch in ([(61, 121), (100, 121), (110, 133), (110, 149), (61, 149)],
                  [(124, 143), (142, 143), (142, 159), (124, 159)],
                  [(152, 142), (187, 142), (189, 159), (152, 159)],
                  [(214, 121), (261, 121), (261, 148), (214, 148)]):
        old |= inside(tim, patch) & dark
    old = gfx.grow(old, 1) & (rgb[..., 2] - rgb[..., 0] < 40) & (lum(rgb) > 0)
    rgb = smooth(rgb, old)
    coma = word(tim, "Coma", [(64, 127), (105, 127), (105, 147), (64, 147)], INK, stroke=1)
    # the far pair in the plain face: brush strokes close up at this size
    rash = word(tim, "Rash", [(124.3, 146), (141.3, 146), (141.3, 157), (124.3, 157)], stroke=1, bold=0.8)
    frenzy = word(tim, "Frenzy", [(155, 145), (187.5, 145), (187.5, 158), (155, 158)], stroke=1, bold=0.8)
    headache = word(tim, "Headache", [(214, 128), (262, 128), (262, 146), (214, 146)], INK, stroke=1)
    cover = np.maximum.reduce([coma, rash, frenzy, headache])
    lay(tim, rgb, old, (cover, (12, 12, 14)))


# --- the wasp bag

@redraw(484)
def bag(tim):
    rgb = tim.rgb().astype(int)
    h, w = tim.px.shape
    y, x = np.mgrid[0:h, 0:w]
    region = inside(tim, [(137, 141), (162, 141), (166, 166), (167, 190), (136, 190), (138, 165)])
    # the fold that crosses the lettering stays
    a, b = np.array((133.4, 176.8)), np.array((162, 151))
    d = (b - a) / np.linalg.norm(b - a)
    fold = np.abs((x - a[0]) * d[1] - (y - a[1]) * d[0]) < 1.4
    old = region & (lum(rgb) < 100)
    old = gfx.grow(old, 1) & region & ~fold
    rgb = smooth(rgb, old)
    cover = word(tim, "Goho Bag", along((150.5, 141.5), (151, 190.5), 19), stroke=1, widen=1.2, bold=0.7)
    lay(tim, rgb, old, (cover, (22, 18, 12)))
