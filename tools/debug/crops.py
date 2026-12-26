"""Sheet of one region of many shots, doubled in size: the text boxes of a viewer or tour run side by side.

    python -X utf8 tools/debug/crops.py OUT.png 0,130,320,240 "work/qa/torture/run000/view_*.png" [more globs]
        [--cols 2] [--zoom 2]
"""
import argparse
import glob
import sys

from PIL import Image


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("box", help="left,top,right,bottom")
    ap.add_argument("shots", nargs="+")
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--zoom", type=int, default=2)
    a = ap.parse_args()
    box = tuple(int(n) for n in a.box.split(","))
    shots = [f for g in a.shots for f in sorted(glob.glob(g))]
    if not shots:
        sys.exit("no shots match")
    w, h = (box[2] - box[0]) * a.zoom, (box[3] - box[1]) * a.zoom
    sheet = Image.new("RGB", (a.cols * (w + 6), -(-len(shots) // a.cols) * (h + 6)), "magenta")
    for n, shot in enumerate(shots):
        crop = Image.open(shot).convert("RGB").crop(box).resize((w, h), Image.NEAREST)
        sheet.paste(crop, (n % a.cols * (w + 6), n // a.cols * (h + 6)))
    sheet.save(a.out)
    print(f"{len(shots)} crops, row by row:", " ".join(s.replace("\\", "/").rsplit("/", 1)[-1] for s in shots))
    return 0


if __name__ == "__main__":
    sys.exit(main())
