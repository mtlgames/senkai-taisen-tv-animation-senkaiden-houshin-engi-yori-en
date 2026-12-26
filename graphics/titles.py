"""Chapter cards (TIM/S04), the chapter list (S13) and the enemy names on the seal scroll (S05)."""
import numpy as np

import gfx
from gfx import redraw

BRUSH = "KaushanScript-Regular.ttf"
CHAPTERS = ["The Hoshin Project Begins", "The Genius Doshi of Kongrong", "The Paope Human", "The Buseio of Yin",
            "The Second Disciple", "The Juttenkun of Kingo Island", "Sennin World War"]
NAMES = {
    1107: "Chinto", 1108: "Hohitsu", 1109: "Hoso", 1110: "Chokeiho", 1111: "Furin", 1112: "Mareisei",
    1113: "Chokomei", 1114: "Satoru", 1115: "Ryukan", 1116: "Yojin", 1117: "Kohei", 1118: "Koso", 1119: "Bagen",
    1120: "Kokeino", 1121: "Yoka", 1122: "Chinki", 1123: "Kyuin", 1124: "Mareisei", 1125: "Mareiju",
    1126: "Mareikai", 1127: "Mareiko", 1128: "Oma", 1129: "Rikoha", 1130: "Yoshin", 1131: "Koyuken",
    1132: "Yotenkun", 1133: "Sontenkun", 1134: "Kinko Seibo", 1135: "Entenkun", 1136: "Chotenkun", 1137: "Otenkun",
    1138: "Bunchu", 1139: "Shinkohyo", 1140: "Kokutenko", 1141: "Kokibi", 1142: "Okijin", 1143: "Dakki",
    1144: "Totenkun", 1145: "Kokukirin", 1146: "Ryogaku",
}


@redraw(*range(1090, 1104))
def card(tim, ident):
    number, title = divmod(ident - 1090, 2)
    h, w = tim.px.shape
    string = CHAPTERS[number] if title else "Finale" if number == 6 else f"Chapter {number + 1}"
    tim.put_ramp(0, 0, gfx.line(string, BRUSH, 21, w, h, 22), tim.ramp())


@redraw(1228)
def chapter_list(tim):
    h, w = tim.px.shape
    cover = np.zeros((h, w), np.uint8)
    for n in range(5):
        for string, x in ((f"{n + 1}", 8), (CHAPTERS[n], 28)):
            row = gfx.line(string, BRUSH, 18, w, 24, 17, x=x)
            cover[24 * n:24 * n + 24] = np.maximum(cover[24 * n:24 * n + 24], row)
    tim.put_ramp(0, 0, cover, tim.ramp())


@redraw(*NAMES)
def name(tim, ident):
    """Hanging name plates: the name runs down the scroll, the way a book spine is set."""
    cover = gfx.line(NAMES[ident], BRUSH, 24, 108, 32, 21)
    h, w = tim.px.shape
    out = np.zeros((h, w), np.uint8)
    out[1:109] = np.rot90(cover, -1)
    tim.put_ramp(0, 0, out, tim.ramp((0, 0, w - 2, h)))


@redraw(1105)
def scroll(tim):
    x0, y0, x1, y1 = 9, 48, 39, 172
    rgb = tim.rgb()[y0:y1, x0:x1].astype(int)
    letters = gfx.grow((rgb[..., 1] > 40) | (rgb[..., 2] > 48), 1)
    clean = gfx.inpaint(rgb, letters, 40)
    ink = np.rot90(gfx.line("Hoshin List", BRUSH, 24, y1 - y0, x1 - x0, 20), -1)
    tim.put_rgb(x0, y0, gfx.blend(clean, ink * 0.85, (222, 206, 214)))
