"""build.py: pack the disc into build/senkai_en.cue with "(Track 1).bin" and "(Track 2).bin" beside it.

    python -X utf8 tools/build.py [--pristine]

The dump is checked against rom.sha1, unpacked once to work/tree with dumpsxiso (paths in layout.xml stay relative,
so a copy of the layout can pack a different tree), then packed with mkpsxiso. mkpsxiso writes one image; it is cut
at the data track's length, because the release patch applies to the player's Track 1 file only.
--pristine packs the untouched tree to work/identity/ (the identity test does the same)."""
import argparse
import subprocess
import sys
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom"
NAME = "Senkai Taisen - TV Animation Senkaiden Houshin Engi yori (Japan)"
LAYOUT = ROOT / "work" / "layout.xml"
TRACK2 = ROM / f"{NAME} (Track 2).bin"
CHUNK = 1 << 24


def tool(name):
    hits = [p for p in (ROOT / "tools" / "mkpsxiso").rglob(f"{name}*") if p.stem == name and p.is_file()]
    if not hits:
        sys.exit(f"{name} not found: run fetch_emu.py mkpsxiso (see AGENTS.md)")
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pristine", action="store_true")
    a = ap.parse_args()
    check_rom.check()
    unpack()
    if a.pristine:
        print(pack(LAYOUT, ROOT / "work" / "identity", "identity"))
    else:  # no translated files yet: phases 5-7 patch a copy of the tree here
        print(pack(LAYOUT, ROOT / "build", "senkai_en"))


if __name__ == "__main__":
    main()
