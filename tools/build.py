"""build.py: pack the disc into build/senkai_en.cue with "(Track 1).bin" and "(Track 2).bin" beside it.

    python -X utf8 tools/build.py                 the English build
    python -X utf8 tools/build.py --text marker   build/senkai_marker.cue: every string shows its id
    python -X utf8 tools/build.py --text stress   build/senkai_stress.cue: strings of twice the Japanese length
    python -X utf8 tools/build.py --text jp       build/senkai_jp.cue: the renderer patch with the original text
    python -X utf8 tools/build.py --pristine      the untouched tree, to work/identity/ (as the identity test does)

The dump is checked against rom.sha1, unpacked once to work/tree with dumpsxiso (paths in layout.xml stay relative,
so a copy of the layout can pack a different tree), then packed with mkpsxiso. Changed files go to work/en (or
work/<text>) and a copy of the layout points at them; files that grow eat the filler at the end of the data track.
mkpsxiso writes one image; it is cut at the data track's length, because the release patch applies to the player's
Track 1 file only."""
import argparse
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom"
NAME = "Senkai Taisen - TV Animation Senkaiden Houshin Engi yori (Japan)"
WORK = ROOT / "work"
TREE = WORK / "tree"
LAYOUT = WORK / "layout.xml"
TRACK2 = ROM / f"{NAME} (Track 2).bin"
CHUNK = 1 << 24
SECTOR = 2048


def tool(name, folder="mkpsxiso"):
    hits = [p for p in (ROOT / "tools" / folder).rglob(f"{name}*") if p.stem == name and p.is_file()]
    if not hits:
        sys.exit(f"{name} not found: run fetch_emu.py {folder} (see AGENTS.md)")
    return hits[0]


def run(args):
    # stdin=DEVNULL: an unattended caller may have no valid stdin handle, and capturing output would try to copy it
    r = subprocess.run([str(a) for a in args], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       errors="replace")
    if r.returncode:
        sys.exit(f"{Path(args[0]).name} failed ({r.returncode}):\n{(r.stdout + r.stderr)[-2000:]}")


def unpack():
    if LAYOUT.is_file():
        return
    LAYOUT.parent.mkdir(exist_ok=True)
    partial = LAYOUT.with_suffix(".tmp")
    run([tool("dumpsxiso"), "-x", "work/tree", "-s", partial.relative_to(ROOT).as_posix(), ROM / f"{NAME}.cue"])
    partial.replace(LAYOUT)  # only a finished dump gets the final name


def copy(src, dst, count):
    while count:
        block = src.read(min(CHUNK, count))
        if not block:
            sys.exit("packed image is shorter than expected")
        dst.write(block)
        count -= len(block)


def pack(layout, out_dir, stem):
    """Pack layout into out_dir; returns the cue path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    whole, whole_cue = out_dir / f"{stem}.tmp.bin", out_dir / f"{stem}.tmp.cue"
    run([tool("mkpsxiso"), "-y", "-q", "-o", whole, "-c", whole_cue, layout])
    whole_cue.unlink()
    track1, track2 = out_dir / f"{stem} (Track 1).bin", out_dir / f"{stem} (Track 2).bin"
    audio = TRACK2.stat().st_size
    with open(whole, "rb") as f:
        with open(track1, "wb") as t1:
            copy(f, t1, whole.stat().st_size - audio)
        with open(track2, "wb") as t2:
            copy(f, t2, audio)
    whole.unlink()
    cue = out_dir / f"{stem}.cue"
    cue.write_text(
        f'FILE "{track1.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
        f'FILE "{track2.name}" BINARY\n  TRACK 02 AUDIO\n    INDEX 00 00:00:00\n    INDEX 01 00:02:00\n',
        encoding="ascii")
    return cue


def renderer(out):
    """The program with the proportional renderer (asm/vwf.asm); returns its bytes. Builds of several kinds may run
    side by side, but the paths in vwf.asm are fixed: one at a time through this step."""
    import font
    import savelist
    import subs
    import textheight
    out.mkdir(parents=True, exist_ok=True)
    lock = out / "lock"
    for _ in range(600):
        try:
            lock.touch(exist_ok=False)
            break
        except (FileExistsError, PermissionError):  # Windows refuses while the other build deletes it
            time.sleep(0.1)
    else:
        sys.exit(f"{lock} stays: no other build running? Delete it.")
    try:
        font.write(out)
        for module in (subs, savelist, textheight):
            module.write(out, (TREE / "SLPS_027.36").read_bytes())
        run([tool("armips", "armips"), "asm/vwf.asm", "-erroronwarning", "-root", ROOT])
        return (out / "SLPS_027.36").read_bytes()
    finally:
        lock.unlink()


def layout_for(changed, files):
    """A copy of the layout that takes the changed files (relative paths) from the folder `files`."""
    tree = ET.parse(LAYOUT)
    directory = tree.getroot().find("track/directory_tree")
    grown = 0
    for rel in changed:
        node = directory
        for part in rel.parts[:-1]:
            node = next(d for d in node.findall("dir") if d.get("name") == part)
        node = next(f for f in node.findall("file") if f.get("name") == rel.name)
        node.set("source", (files / rel).relative_to(WORK).as_posix())
        old, new = ((base / rel).stat().st_size for base in (TREE, files))
        grown += -(-new // SECTOR) + (-old // SECTOR)
    filler = max(directory.iter("dummy"), key=lambda d: int(d.get("sectors")))
    filler.set("sectors", str(max(0, int(filler.get("sectors")) - grown)))
    path = WORK / f"layout_{files.name}.xml"
    tree.write(path, encoding="utf-8")
    return path, grown


def build(kind, name=None):
    import insert
    import marker
    name = name or kind
    files = WORK / name
    if files.is_dir():
        shutil.rmtree(files)  # only this script writes there
    exe = renderer(WORK / "gen")
    if kind == "en":
        texts = {i: e["en"] for i, e in insert.load().items() if e["en"]}
    else:
        texts = {} if kind == "jp" else marker.texts(kind)
    changed, report, used = insert.write_all(files, texts, exe)
    if kind == "en":
        import gfx
        changed = gfx.apply(files, changed)
    layout, grown = layout_for(changed, files)
    print(f"{len(texts)} strings, {len(changed)} files changed, {grown} sectors grown, string pool {used} bytes")
    for ident, need, room in report.long:
        print(f"TOO LONG {ident}: {need} bytes, room for {room}")
    print(pack(layout, ROOT / "build", f"senkai_{name}"))
    return 1 if report.long and kind == "en" else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pristine", action="store_true")
    ap.add_argument("--text", choices=("en", "jp", "marker", "stress", "wide"), default="en")
    ap.add_argument("--name", help="build/senkai_NAME.cue instead, while something still runs on the other build")
    a = ap.parse_args()
    if a.name and not re.fullmatch(r"dev\w*", a.name):  # its folder under work/ is emptied first
        ap.error("--name must start with dev")
    check_rom.check()
    unpack()
    if a.pristine:
        print(pack(LAYOUT, WORK / "identity", "identity"))
        return 0
    return build(a.text, a.name)


if __name__ == "__main__":
    sys.exit(main())
