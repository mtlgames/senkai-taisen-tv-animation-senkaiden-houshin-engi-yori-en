"""Title screens (subtitle and copyright lines; the Japanese logo stays, ruling D5), the preview card, the opening
credit and the thank-you screen."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import gfx
from gfx import redraw

BRUSH = "KaushanScript-Regular.ttf"
NARROW = "BarlowCondensed-SemiBold.ttf"
SERIF = "Almendra-Bold.ttf"
SUBTITLE = "From the TV Animation Senkaiden Hoshin Engi"


# --- arrays

def grown(a, r):
    """Coverage (uint8) fattened by a round brush of radius r pixels."""
    out = a.copy()
    n = int(r)
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            if dx * dx + dy * dy <= r * r:
                out = np.maximum(out, np.roll(np.roll(a, dy, 0), dx, 1))
    return out


def blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),
                      float) / 255


def soften(rgb, r):
    return np.asarray(Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), float)


def lay(rgb, a, colour):
    a = np.clip(a, 0, 1)[..., None]
    return rgb * (1 - a) + np.asarray(colour, float) * a


def write(tim, rgb, dither=5):
    """Put the changed pixels of an RGB picture of the whole screen back, lightly dithered in soft areas."""
    old = tim.rgb().astype(float)
    changed = np.abs(rgb - old).sum(2) > 1.5
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47
    h, w = changed.shape
    noise = np.tile(bayer, (h // 4, w // 4))[..., None] * dither
    tim.put_rgb(0, 0, np.clip(rgb + noise, 0, 255).round().astype(int), changed)


def over(rgb, cover, x, y, colour, outline=None, r=1.0):
    """Lay a 1x coverage array (0-255) at x, y, with an outline of radius r under it."""
    full = np.zeros(rgb.shape[:2], np.uint8)
    full[y:y + cover.shape[0], x:x + cover.shape[1]] = cover
    if outline is not None:
        p = np.pad(full, 2)
        rgb = lay(rgb, np.clip(gfx.grow(p, int(r))[2:-2, 2:-2] / 255 * 1.3, 0, 1), outline)
    return lay(rgb, full / 255, colour)


# --- the title screens

def subtitle(rgb, string, x0, x1, y, size, colour, glow):
    """One narrow line between x0 and x1 with a soft pale glow."""
    for s in range(size, 7, -1):
        cover = gfx.text(string, NARROW, s, spacing=0.25)
        if cover.shape[1] <= x1 - x0:
            break
    full = np.zeros((240, 320))
    x = (x0 + x1 - cover.shape[1]) // 2
    full[y:y + cover.shape[0], x:x + cover.shape[1]] = cover / 255
    rgb = lay(rgb, blur(grown((full * 255).astype(np.uint8), 1.5) / 255, 1.0) * 0.6, glow)
    return lay(rgb, full * 1.25, colour)


def credits(rgb, year, bandai):
    """The white Japanese credit line becomes one narrow line in the same place: the game blinks "PUSH START button"
    right above it. (c)BANDAI 2000 under it, from row `bandai`, stays."""
    top = bandai - 21
    letters = np.zeros((240, 320), bool)
    letters[top:bandai, 6:314] = rgb[top:bandai, 6:314].min(2) >= 165
    mask = gfx.grow(letters, 3)
    mask[bandai:] = False
    rgb = gfx.inpaint(rgb, mask, 60).astype(float)
    ink, edge = (242, 244, 240), (20, 24, 24)
    line = gfx.text("Tsutomu Ano, Ryu Fujisaki/Shueisha, TV Tokyo, Hoshin Project" + year, NARROW, 11, spacing=0.35)
    sign = Image.new("L", (80, 80))  # the copyright sign, drawn 8x
    d = ImageDraw.Draw(sign)
    d.ellipse([3, 3, 76, 76], outline=255, width=9)
    d.arc([21, 21, 59, 59], 40, 320, fill=255, width=9)
    sign = np.asarray(sign.resize((10, 10), Image.BOX))
    x = 160 - (12 + line.shape[1]) // 2
    rgb = over(rgb, sign, x, bandai - 13, ink, edge)
    return over(rgb, line, x + 12, bandai - 13, ink, edge)


@redraw(1084, 50)
def title(tim, ident):
    rgb = tim.rgb().astype(float)
    # on 00050 the Japanese line has the year and both lines sit higher
    rgb = credits(rgb, " 1999", 200) if ident == 50 else credits(rgb, "", 204)

    # the old subtitle: thin dark letters under the frame, found against the median of their surroundings
    grey = Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).convert("L")
    local = np.asarray(grey.filter(ImageFilter.MedianFilter(9)), float)
    letters = np.zeros((240, 320), bool)
    letters[134:148, 84:236] = (local - np.asarray(grey, float))[134:148, 84:236] > 14
    rgb = gfx.inpaint(rgb, gfx.grow(letters, 1), 20).astype(float)

    rgb = subtitle(rgb, "Senkai Taisen - " + SUBTITLE, 20, 300, 136, 13, (16, 14, 14), (185, 172, 148))
    write(tim, rgb)


@redraw(597)
def title_blue(tim):
    rgb = tim.rgb().astype(float)
    rgb = credits(rgb, " 1999", 204)

    # the subtitle strip and its reading, inside the bottom of the frame; the big characters end above it
    mask = np.zeros((240, 320), bool)
    mask[145:160, 89:233] = True
    clean = gfx.inpaint(rgb, mask, 300).astype(float)
    rgb = np.where(mask[..., None], soften(clean, 1.5), rgb)

    rgb = subtitle(rgb, SUBTITLE, 89, 233, 148, 13, (12, 28, 66), (216, 220, 178))
    write(tim, rgb)


# --- the preview card

def quilt(rgb, area, usable, size=20, step=13, seed=7):
    """Texture for `area` (bool): feathered patches of the picture taken where `usable` is true everywhere."""
    h, w = area.shape
    total_bad = np.zeros((h + 1, w + 1), int)
    total_bad[1:, 1:] = (~usable).cumsum(0).cumsum(1)
    bad = (total_bad[size:, size:] - total_bad[:-size, size:] - total_bad[size:, :-size]
           + total_bad[:-size, :-size])
    ys, xs = np.nonzero(bad == 0)
    rng = np.random.default_rng(seed)
    ramp = np.minimum(np.arange(1, size + 1), np.arange(size, 0, -1)) / (size / 2)
    weight = np.outer(ramp, ramp) ** 2
    total, count = np.zeros((h + 2 * size, w + 2 * size, 3)), np.zeros((h + 2 * size, w + 2 * size))
    mean = rgb[usable].mean(0)
    for y in range(-size // 2, h, step):
        for x in range(-size // 2, w, step):
            k = rng.integers(len(ys))
            patch = rgb[ys[k]:ys[k] + size, xs[k]:xs[k] + size] - mean
            total[y + size:y + 2 * size, x + size:x + 2 * size] += patch * weight[..., None]
            count[y + size:y + 2 * size, x + size:x + 2 * size] += weight ** 2
    fill = mean + total / np.sqrt(np.maximum(count, 1e-9))[..., None]
    return fill[size:size + h, size:size + w]


@redraw(51)
def preview(tim):
    rgb = tim.rgb().astype(float)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    letters = ((r > 110) & (r - g > 50)) | ((r > 165) & (g > 150) & (b > 140))
    letters = gfx.grow(letters, 3)
    # under the red text: the surroundings (which carries the embossed logo's strokes on) plus the marble's grain
    base = gfx.inpaint(rgb, letters, 200).astype(float)
    texture = quilt(rgb, letters, ~letters)
    rgb = np.where(letters[..., None], base + (texture - soften(texture, 3)), rgb)

    red, white = (236, 24, 48), (244, 236, 232)

    def line(rgb, string, width, height, y):
        cover = gfx.fit(string, BRUSH, width, height)
        return over(rgb, cover, 160 - cover.shape[1] // 2, y + (height - cover.shape[0]) // 2, red, white, 2)

    rgb = line(rgb, "PlayStation", 200, 30, 30)
    rgb = line(rgb, "Senkai Taisen", 296, 62, 68)
    cover = gfx.text(SUBTITLE, NARROW, 16, spacing=0.3)
    rgb = over(rgb, cover, 160 - cover.shape[1] // 2, 139, red, white, 1)
    rgb = line(rgb, "Now in Production", 240, 32, 184)
    write(tim, rgb, dither=4)


# --- the small screens

@redraw(1072)
def attract_subtitle(tim):
    """24 bit: the background is a repeating pattern, so the rows of the subtitle are copied from a tile higher."""
    rgb = tim.rgb().astype(float)
    top, bottom = 208, 232
    band = rgb[120:208]
    period = min(range(16, 72), key=lambda p: np.abs(band[p:] - band[:-p]).mean())
    shift = min(range(-32, 33), key=lambda s: np.abs(band[period:] - np.roll(band[:-period], s, 1)).mean())
    old = rgb.copy()
    for y in range(top, bottom):
        source, x = y - period, shift
        while source >= top:
            source, x = source - period, x + shift
        rgb[y] = np.roll(old[source], x, 0)
    cover = gfx.text("~" + SUBTITLE + "~", NARROW, 14, spacing=0.4)
    ink = np.flatnonzero(cover.max(1) > 0)
    x, y = 160 - cover.shape[1] // 2, 218 - ink[0]  # the movie's picture covers everything down to row 215
    rgb = over(rgb, cover, x, y, (246, 248, 255), (40, 88, 216), 2)
    changed = np.abs(rgb - old).sum(2) > 0.5
    tim.px[changed] = rgb[changed].round().clip(0, 255).astype(np.uint8)


@redraw(1074)
def thank_you(tim):
    rgb = tim.rgb().astype(float)
    grey = Image.fromarray(rgb.astype(np.uint8)).convert("L")
    local = np.asarray(grey.filter(ImageFilter.MedianFilter(11)), float)
    lum = np.asarray(grey, float)
    r, g = rgb[..., 0], rgb[..., 1]
    letters = np.zeros((240, 320), bool)
    for x0, y0, x1, y1 in ((56, 48, 264, 80), (40, 130, 282, 166), (32, 164, 290, 194)):
        box = (slice(y0, y1), slice(x0, x1))
        letters[box] = ((lum - local > 22) & (g - r > -6) & (lum > 95))[box]
    rgb = gfx.inpaint(rgb, gfx.grow(letters, 2), 30).astype(float)

    ink, edge = (196, 232, 188), (18, 34, 22)

    def line(rgb, string, size, cy):
        cover = gfx.text(string, SERIF, size, spacing=0.5)
        x, y = 160 - cover.shape[1] // 2, cy - cover.shape[0] // 2
        full = np.zeros((240, 320))
        full[y:y + cover.shape[0], x:x + cover.shape[1]] = cover / 255
        halo = blur(grown((full * 255).astype(np.uint8), 2) / 255, 1.5)
        rgb = lay(rgb, halo * 0.75, edge)
        return lay(rgb, full * 1.2, ink)

    rgb = line(rgb, "Thank you for playing.", 22, 65)
    rgb = line(rgb, "Press the START button to", 21, 149)
    rgb = line(rgb, "return to the title screen", 21, 177)
    write(tim, rgb)


@redraw(600)
def opening_credit(tim):
    rgb = np.zeros((240, 320, 3))
    lines = [("Based on \u2018Hoshin Engi,\u2019 translated by", 87), ("Tsutomu Ano (Kodansha Bunko)", 104),
             ("Original story: Ryu Fujisaki, \u2018Hoshin Engi\u2019", 134),
             ("(Weekly Shonen Jump, Shueisha)", 151)]
    for string, y in lines:
        cover = gfx.line(string, NARROW, 15, 320, 20, 15)
        rgb[y - 6:y + 14] = lay(rgb[y - 6:y + 14], cover / 255, (235, 235, 235))
    tim.put_rgb(0, 0, rgb.round().astype(int))
