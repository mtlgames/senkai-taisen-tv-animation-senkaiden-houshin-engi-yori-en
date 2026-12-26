"""Which redrawn pictures (docs/re/graphics.tsv) the runs of tools/debug/qa.py had on screen, in English.

    python -X utf8 tools/debug/pictures.py [--list]      exit 1 when a redrawn picture was in no shot

Large pictures: the pixels the redraw changed are looked up in every shot at the edges and the middle of the screen; found
= they match the English version and not the original. Small ones: every redrawn word, anywhere in the menu shots. The
shots go to work/qa/sheets/pictures/ (large_*, words_*). Pictures no run can show are in docs/pictures_unshown.tsv.
"""
import argparse
import hashlib
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import gfx  # noqa: E402
import qa  # noqa: E402
import scripts  # noqa: E402
import tour  # noqa: E402
import vm  # noqa: E402

OUT = ROOT / "work/qa/sheets/pictures"
POINTS, CLOSE, ENOUGH = 200, 16, 0.45  # pixels compared; difference (0-255) of a match; share: a box may hide some
QUICK = (197,)  # flies past in a few frames
TIGHT = (15, 16, 64, 65, 69)  # sheets of the minigames: words that the game places apart stand close together
WORD = 0.7  # correlation that counts as found, for the words of small pictures
WAIVED = ROOT / "docs/pictures_unshown.tsv"  # id, reason: looked at in the render only
DONE = ROOT / "work/qa/pictures_seen.txt"  # the last search that found all: a hash of its shots and redraws, its result


def grey(rgb):
    """The mean of the colours, in a byte."""
    return (rgb.astype(np.uint16).sum(2) // 3).astype(np.uint8)


def shots():
    """The names and grey pictures of all shots of the English build."""
    paths = [p for run in qa.all_runs() for p in sorted(run.glob("*.png"))]

    def load(path):
        image = Image.open(path)
        return grey(np.asarray(image.convert("RGB"))) if image.size == (320, 240) else None

    with ThreadPoolExecutor(12) as pool:
        found = [(p, a) for p, a in zip(paths, pool.map(load, paths)) if a is not None]
    return [p for p, _ in found], np.stack([a for _, a in found])


def look(ident, screens):
    """(share of matching pixels, index of the shot, x, y of the picture on it) of the best match. Pixels that got
    lighter and pixels that got darker count apart, and the worse share is taken: a black screen matches neither."""
    tim = gfx.draw(ident)
    h, w = tim.px.shape[:2]
    best = (0.0, -1, 0, 0)
    for pal in range(1 if tim.pals is None else min(len(tim.pals), 4)):
        new, old = (grey(tim.rgb(pal, px)).astype(np.int16) for px in (tim.px, tim.orig))
        sides = []
        for side in (new - old > 40, old - new > 40):
            ys, xs = np.nonzero(side)
            pick = np.random.default_rng(ident).permutation(len(ys))[:POINTS]
            if len(pick) >= 20:
                sides.append((ys[pick], xs[pick], new[ys[pick], xs[pick]]))
        for dx in {0, (320 - w) // 2, 320 - w}:
            for dy in {0, (240 - h) // 2, 240 - h}:
                share = np.ones(len(screens))
                for ys, xs, want in sides:
                    x, y = xs + dx, ys + dy
                    inside = (x >= 0) & (x < 320) & (y >= 0) & (y < 240)
                    seen = screens[:, y[inside], x[inside]].astype(np.int16)
                    share = np.minimum(share, (np.abs(seen - want[inside]) < CLOSE).sum(1) / len(want))
                n = int(share.argmax())
                if sides and share[n] > best[0]:
                    best = (float(share[n]), n, dx, dy)
    return best


def words(ident):
    """The parts of a small picture that were redrawn, one a word or a line of words: [(x, y, w, h)]."""
    tim = gfx.draw(ident)
    if ident == 643:  # the names of the world map: signs of 16 x 40 without gaps
        return [(x, y, 16, 40) for y in (0, 40) for x in range(0, 112 if y == 0 else 80, 16)]
    changed = (tim.px != tim.orig).reshape(*tim.px.shape[:2], -1).any(2).astype(np.uint8)
    reach = (1, 7) if ident in TIGHT else (5, 13)
    _, _, boxes, _ = cv2.connectedComponentsWithStats(cv2.dilate(changed, np.ones(reach, np.uint8)))
    return [(int(x), int(y), int(w), int(h)) for x, y, w, h, area in boxes[1:] if w >= 16 and h >= 9 and area > 150]


def find(ident, box, screens):
    """(score, index of the shot, x, y) of the best place for one part of a small picture. The score is a correlation,
    so fades and tints do not matter; a place that looks more like the original counts as 0."""
    tim, best = gfx.draw(ident), (0.0, -1, 0, 0)
    x, y, w, h = box
    tried = set()
    pals = range(1 if tim.pals is None else len(tim.pals))
    subtracted = ident in range(1107, 1147)  # the Hoshin List draws white names as black ink on its paper
    for pal in pals:
        new, old = (grey(tim.rgb(pal, px))[y:y + h, x:x + w] for px in (tim.px, tim.orig))
        if subtracted:
            new, old = 255 - new, 255 - old
        if new.std() < 12 or new.tobytes() in tried or len(tried) == 3:
            continue
        tried.add(new.tobytes())
        for n, screen in enumerate(screens):
            if h > 240 or w > 320:
                continue
            _, score, _, (sx, sy) = cv2.minMaxLoc(cv2.matchTemplate(screen, new, cv2.TM_CCOEFF_NORMED))
            if score > max(best[0], 0.5):
                part = screen[sy:sy + h, sx:sx + w]
                if old.std() < 1 or cv2.matchTemplate(part, old, cv2.TM_CCOEFF_NORMED)[0, 0] < score:
                    best = float(score), n, sx, sy
    return best


def small_pictures(a, rows, names, screens):
    """Every redrawn word of the small pictures, found in the shots of the menu runs: work/qa/sheets/pictures/words_*."""
    keep, last = [], None
    for n, name in enumerate(names):
        if "_menus" in name.relative_to(qa.PLAY).parts[0]:
            if last is None or (np.abs(screens[n].astype(np.int16) - last) > 24).mean() > 0.01:
                keep.append(n)
                last = screens[n].astype(np.int16)
    some = screens[keep]
    jobs = [(r, box) for r in rows for box in words(int(r[0]))]
    with ThreadPoolExecutor(12) as pool:
        found = list(pool.map(lambda j: find(int(j[0][0]), j[1], some), jobs))
    cells, best = [], {}
    for (r, box), (score, n, x, y) in zip(jobs, found):
        best[r[0]] = max(best.get(r[0], 0), score)
        if a.list or score < WORD:
            print("seen " if score >= WORD else "MISSING", r[0], "%d,%d,%d,%d" % box, f"{score:4.2f}",
                  names[keep[n]].relative_to(qa.PLAY).as_posix() if n >= 0 else "-", r[7][:50], sep="  ")
        if score >= WORD:
            left, top = min(max(0, x + box[2] // 2 - 80), 160), min(max(0, y + box[3] // 2 - 60), 120)
            shot = Image.open(names[keep[n]]).convert("RGB").crop((left, top, left + 160, top + 120))
            cells.append(shot.resize((480, 360), Image.NEAREST))
    qa.pack(OUT, "words", cells, 4, 4)
    print(f"{sum(f[0] >= WORD for f in found)} of {len(found)} words of small pictures seen in {len(keep)} menu shots")
    return [r for r in rows if best.get(r[0], 0) < WORD]


def spots(ident):
    """[(scene, offset in the English script)]: the first instruction of each scene that shows this picture: 92 a
    character or a full picture, 8C a background; argument 1 or 0 is its number in the scene's archive."""
    out = {}
    for rel, base, item, _ in gfx.places()[ident]:
        if not rel.startswith("SCP/") or base is None:
            continue
        old = list(scripts.chunks(gfx.TREE / rel))
        for (n, start, _, _), (_, _, data, _), end in zip(old, scripts.chunks(ROOT / "work/en" / rel),
                                                          [c[1] for c in old[1:]] + [1 << 40]):
            if start < base < end:
                seen, _ = vm.disasm(data[4:])
                for (at, mode), (_, kind, op, args) in sorted(seen.items(), key=lambda s: s[0]):
                    if kind == "op" and mode == "code" and op in (0x92, 0x8C) and args[op == 0x92][1] == item:
                        out.setdefault(f"av{Path(rel).stem[2:4].lstrip('0')}{Path(rel).stem[6]}_{n:03d}", at)
    return list(out.items())


def show(a, idents):
    """Jump into the scene right before the picture and take a shot every 15 frames."""
    state = tour.base_state("en", a.rom)
    jobs = {}
    for ident in idents:
        found = spots(ident)
        if not found:
            print(f"{ident:05d} is in no scene: needs a route in menus.tsv")
        for scene, at in found[:4]:
            jobs[f"{ident:05d}_{scene}"] = scene, at

    def run(job):
        scene, at = jobs[job]
        keys = "120 -;" + ("3 -;" * 160 if int(job[:5]) in QUICK else "15 -;" * 49) + "15 circle;60 -;60 circle;60 -"
        return qa.emu(a.rom, state, qa.PLAY / "en_pictures" / job, "--var", f"SCENE='{scene}'", "--var", f"MENU='{keys}'",
                      "--var", f"INJECT='2a 0100 {at % 256:02x}{at // 256:02x}'", "--frames", "3000")

    print(Counter(qa.run_pool(jobs, run, workers=8).values()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="every picture with its shot")
    ap.add_argument("--show", action="store_true", help="first run the scenes of all redrawn scene pictures, 5 a second")
    ap.add_argument("--rom", default=qa.EN)
    a = ap.parse_args()
    gfx.modules()
    rows = [line.split("\t") for line in gfx.SURVEY.read_text(encoding="utf-8").splitlines()[1:]]
    if a.show:
        show(a, [int(r[0]) for r in rows if int(r[0]) in gfx.REDRAWS and r[3].startswith("SCP/")])
    key = inputs()
    if not a.list and DONE.is_file() and DONE.read_text(encoding="utf-8").split("\n", 1)[0] == key:
        print(DONE.read_text(encoding="utf-8").split("\n", 1)[1].strip(), "(same shots and redraws as in the last search)")
        return 0
    code, summary = search(a, rows)
    if code == 0:
        DONE.write_text(f"{key}\n{summary}\n", encoding="utf-8")
    return code


def inputs():
    """A hash of all that decides the answer: every shot (path, size, time) and the files the redraws are made from."""
    sha = hashlib.sha1()
    for path in (p for run in qa.all_runs() for p in sorted(run.glob("*.png"))):
        stat = path.stat()
        sha.update(f"{path} {stat.st_size} {stat.st_mtime_ns}\n".encode())
    for path in [Path(__file__), ROOT / "tools/gfx.py", gfx.SURVEY, WAIVED, *sorted((ROOT / "graphics").glob("*.py")),
                 *sorted(p for p in gfx.FONTS.rglob("*") if p.is_file())]:
        sha.update(path.read_bytes())
    return sha.hexdigest()


def search(a, rows):
    """(exit code, summary line): prints what no shot has."""
    names, screens = shots()
    big = [r for r in rows if int(r[0]) in gfx.REDRAWS and int(r[5].split("x")[0]) >= 300]
    small = [r for r in rows if int(r[0]) in gfx.REDRAWS and r not in big]
    with ThreadPoolExecutor(8) as pool:
        found = dict(zip((r[0] for r in big), pool.map(lambda r: look(int(r[0]), screens), big)))
    OUT.mkdir(parents=True, exist_ok=True)
    waived = {line.split("\t")[0] for line in WAIVED.read_text(encoding="utf-8").splitlines()[1:]}
    missing = 0
    for r in big:
        score, n, dx, dy = found[r[0]]
        ok = score >= ENOUGH or r[0] in waived
        missing += not ok
        if a.list or not ok:
            print("seen " if ok else "MISSING", r[0], f"{score:4.2f}", names[n].relative_to(qa.PLAY).as_posix() if n >= 0
                  else "-", r[3], r[7][:60], sep="  ")
    qa.pack(OUT, "large", [Image.open(names[found[r[0]][1]]).convert("RGB").resize((640, 480), Image.NEAREST)
                           for r in big if found[r[0]][0] >= ENOUGH], 2, 3)
    summary = f"{len(big) - missing} of {len(big)} large pictures seen in {len(names)} shots"
    print(summary)
    unseen = small_pictures(a, small, names, screens)
    unseen = [r for r in unseen if r[0] not in waived]
    for r in unseen:
        print("NO WORD SEEN", r[0], r[3], r[7][:60], sep="  ")
    return (1 if missing or unseen else 0), summary


if __name__ == "__main__":
    sys.exit(main())
