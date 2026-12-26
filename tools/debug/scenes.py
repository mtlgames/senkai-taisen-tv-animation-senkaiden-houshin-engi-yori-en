"""Write tools/debug/scenes.tsv: one warp scene per script (every AV chunk and every SCP/MAIN script).

    python -X utf8 tools/debug/scenes.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import scripts  # noqa: E402

FLAG, FRAMES = "0x800C6A05=1", 11600


def names(tree):
    for path in scripts.files(tree):
        bu, no = map(int, re.match(r"AV(\d\d)_(\d\d)", path.name).groups())
        for index, *_ in scripts.chunks(path):
            yield f"av{bu * 10 + no:02d}_{index:03d}"
    for path in sorted(Path(tree).glob("SCP/MAIN/S*.BIN")):
        ids = {"SED": 18}
        yield f"main_{ids[path.stem] if path.stem in ids else int(path.stem[1:]):02d}"
    # SCP/MAIN/AMAP.BIN (id 19) is world-map data, not a script: jumping into it crashes. The map scenes show it.


if __name__ == "__main__":
    rows = list(names(ROOT / "work" / "tree"))
    out = ROOT / "tools" / "debug" / "scenes.tsv"
    head = "# scene\tflag (tools/debug/warp.lua)\tframes. Written by tools/debug/scenes.py.\n"
    out.write_text(head + "".join(f"{n}\t{FLAG}\t{FRAMES}\n" for n in rows), encoding="utf-8", newline="\n")
    print(len(rows), "scenes")
