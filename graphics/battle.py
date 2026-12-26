"""Words in the special attacks: textures of the 3D models (HMD/*.BIN, tools/hmd.py; id = 2000 + its number there)."""
import numpy as np
from PIL import Image, ImageDraw

import font
import gfx
from gfx import redraw

BRUSH = "KaushanScript-Regular.ttf"
SHOUT = "Bangers-Regular.ttf"
PLAIN = "BarlowCondensed-SemiBold.ttf"
RED = (248, 0, 0)
# 3x5 pixel capitals for the small ball
TINY = {"G": ".## #.. #.# #.# .##", "O": ".#. #.# #.# #.# .#.", "K": "#.# #.# ##. #.# #.#", "S": ".## #.. .#. ..# ##.",
        "E": "### #.. ##. #.. ###", "I": "### .#. .#. .#. ###"}


def stretched(cover, width, height):
    return np.asarray(Image.fromarray(cover).resize((width, height), Image.BICUBIC))


def slash():
    """The word where the kanji stood: x 14..113, y 38..90."""
    out = np.zeros((128, 128), np.uint8)
    cover = gfx.fit("Slash!", BRUSH, 100, 52, stroke=1)
    h, w = cover.shape
    out[64 - h // 2:64 - h // 2 + h, 64 - w // 2:64 - w // 2 + w] = cover
    return out


@redraw(2098, 2099, 2100, 2101, 2102, 2103)
def slash_frames(tim, ident):
    """斬: the word, the cut through it (98), then its two halves drifting apart, taller, cut off at the edge."""
    cover = slash()
    if ident >= 2100:
        tall = stretched(cover[34:94], 128, 88)
        cover = np.zeros_like(cover)
        if ident % 2 == 0:  # the first line of the stretched kanji lay 7 px above the edge
            cover[:81] = tall[7:]
        else:
            cover[48:] = tall[:80]
    if ident != 2098:
        ramp = tim.ramp()
        tim.put_ramp(0, 0, cover, ramp)
        return
    rgb = gfx.blend(np.zeros((128, 128, 3)), cover, RED)
    line = Image.new("L", (512, 512))
    ImageDraw.Draw(line).line([(-8, 185), (520, 297)], 255, 11)
    rgb = gfx.blend(rgb, np.asarray(line.resize((128, 128), Image.BOX)), (248, 248, 248))
    tim.put_rgb(0, 0, rgb, allowed=tim.used())


@redraw(2380, 2381, 2382, 2383, 2384)
def freeze(tim, ident):
    """動くな！ in five shades; its indices are shuffled in each, so the shades come from the palette."""
    cover = stretched(gfx.fit("Don't\nmove!", SHOUT, 90, 62, leading=-3), 114, 62)
    tim.put_ramp(0, 0, gfx.centre(cover, 128, 64), tim.ramp())


@redraw(2174)
def stone(tim):
    """五光石 down the middle of the big ball. The same ball without a word is picture 2173. On the model the upper edge
    curves away, so the word sits lower than the middle."""
    rgb = gfx.load(2173).rgb().astype(int)
    cover = np.roll(gfx.centre(gfx.text("Goko-\nseki", PLAIN, 34, leading=-8), 128, 128), 16, 0)
    rgb = gfx.blend(rgb, np.roll(cover, (2, 2), (0, 1)), (16, 16, 48))
    tim.put_rgb(0, 0, gfx.blend(rgb, cover, (208, 208, 208)))


@redraw(2701)
def small_stone(tim):
    """五光石 on the ball in flight, 26 px wide."""
    rgb = tim.rgb().astype(int)
    letters = np.zeros((32, 32), bool)
    letters[1:30, 6:23] = True
    bright = rgb.min(2) > 60
    glint = np.zeros_like(letters)
    glint[3:11, 4:9] = True
    rgb = gfx.inpaint(rgb, letters & ~glint & (bright | gfx.grow(bright)))
    mask = np.zeros((32, 32), bool)
    for y, word in ((10, "GOKO"), (17, "SEKI")):
        for n, letter in enumerate(word):
            mask[y:y + 5, 5 + 4 * n:8 + 4 * n] |= np.array([[c == "#" for c in row] for row in TINY[letter].split()])
    ground = tim.px.copy()
    tim.put_rgb(0, 0, rgb, tim.px != ground[0, 0])
    tim.put_rgb(0, 0, np.full((32, 32, 3), (216, 216, 216)), mask)


@redraw(2595, 2596)
def gust(tim, ident):
    """最大瞬間風速 120 m/s, typed on a black screen: the figure and the cursor stay. The word is in the game's own thin
    letters (fonts/vwf_8x12.png), a pixel wider apart."""
    ink, ground = 0, int(np.bincount(tim.orig.ravel()).argmax())
    tim.fill((0, 0, 108, 16), ground)
    sheet = np.asarray(Image.open(font.SHEET).convert("L")) > 127
    wide = font.widths()
    word = "Peak gust:"
    x = 104 - sum(wide[c] + 1 for c in word)
    for c in word:
        cell = ord(c) - font.FIRST
        glyph = sheet[cell // 32 * 12:cell // 32 * 12 + 12, cell % 32 * 8:cell % 32 * 8 + wide[c]]
        tim.px[3:15, x:x + wide[c]][glyph] = ink
        x += wide[c] + 1
