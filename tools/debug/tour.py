"""Warp to scenes on one or more builds: shots every --every frames after the warp.

    python -X utf8 tools/debug/tour.py main_01 av10_003 --rom jp=build/senkai_jp.cue --rom orig
        [--frames 1800] [--every 200] [--mash 60] [--jobs 6] [--out work/qa/tour] [--sheet 6]

orig is the untouched disc. Each build boots cold once, up to just before the warp; its scenes start from that state,
which is remade whenever the build changes (so it never carries another build's code). Shots land in
OUT/<scene>_<build>/f<frame>.png; --sheet N also writes OUT/sheet.png, a row per scene and build with its last N shots.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORIG = "rom/Senkai Taisen - TV Animation Senkaiden Houshin Engi yori (Japan).cue"
WALK = 9500  # frames of the New Game walk in warp.lua that the shared state covers (the warp comes about 9840)


def emu(rom, out, *args):
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "run.txt", "w", encoding="utf-8") as log:
        return subprocess.run(
            [sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", rom, "--out", str(out), "--script",
             "tools/debug/warp.lua", "--debugger", "--stall", "60", *args],
            cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=log).returncode


def stamp(rom):
    return " ".join(str(p.stat().st_mtime_ns) for p in sorted((ROOT / rom).parent.glob(Path(rom).stem + "*")))


def base_state(name, rom):
    """The state of this build during the walk; a cold boot when the build is new."""
    folder = ROOT / "work" / "states" / "tour" / name
    state, made = folder / "walk.sstate", folder / "made.txt"
    if state.is_file() and made.is_file() and made.read_text() == stamp(rom):
        return state
    folder.mkdir(parents=True, exist_ok=True)
    state.unlink(missing_ok=True)
    rc = emu(rom, folder, "--var", "SCENE='main_01'", "--frames", str(WALK), "--shot-every", "900",
             "--state-out", str(state))
    if rc or not state.is_file():
        raise SystemExit(f"{name}: no state (exit {rc}), see {folder / 'run.txt'}")
    made.write_text(stamp(rom))
    return state


def one(job):
    scene, name, rom, state, a = job
    out = Path(a.out) / f"{scene}_{name}"
    for old in out.glob("*.png"):
        old.unlink()
    args = ["--state-in", str(state), "--var", f"SCENE='{scene}'", "--var", "WALK=0", "--var", "FROM_STATE=1",
            "--frames", str(a.frames), "--shot-every", str(a.every)]
    if a.keys:
        args += ["--var", f"MENU='{a.keys}'"]
        args[args.index("--frames") + 1] = str(900 + sum(int(n) for n in re.findall(r"(\d+) ", a.keys)))
        args[args.index("--shot-every") + 1] = "100000"
    if a.poke:
        args += ["--var", f"POKE='{a.poke}'"]
    if a.inject:
        args += ["--var", f"INJECT='{a.inject}'"]
    if a.sav:
        args += ["--sav", a.sav]
    if a.mash:
        args += ["--mash", str(a.mash), "--mash-key", "circle"]
    rc = emu(rom, out, *args)
    log = out / "log.txt"
    warped = log.is_file() and "WARP " in log.read_text(encoding="utf-8", errors="replace")
    return scene, name, rc or (0 if warped else "no warp")


def sheet(a, jobs):
    from PIL import Image, ImageDraw
    kind = "key*.png" if a.keys else "f*.png"
    rows = [(s, n, sorted((Path(a.out) / f"{s}_{n}").glob(kind))[-a.sheet:]) for s, n, *_ in jobs]
    image = Image.new("RGB", (a.sheet * 324, len(rows) * 254))
    draw = ImageDraw.Draw(image)
    for y, (scene, name, shots) in enumerate(rows):
        for x, shot in enumerate(shots):
            draw.text((x * 324, y * 254), f"{scene} {name} {shot.stem}", fill="white")
            image.paste(Image.open(shot).convert("RGB").resize((320, 240)), (x * 324, y * 254 + 12))
    image.save(Path(a.out) / "sheet.png")
    print("sheet:", Path(a.out) / "sheet.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="+")
    ap.add_argument("--rom", action="append", default=[], help="name=path, or orig")
    ap.add_argument("--frames", type=int, default=1800)
    ap.add_argument("--every", type=int, default=200)
    ap.add_argument("--mash", type=int, default=0)
    ap.add_argument("--keys", default="", help='menu presses, "600 down;60 circle;60 -": see warp.lua')
    ap.add_argument("--poke", default="", help='bytes to write, "300 800E93C8 000102": see warp.lua')
    ap.add_argument("--inject", default="", help='script instructions to run, "3c0100180001": see warp.lua')
    ap.add_argument("--sav", default="", help="memory card for the run")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--sheet", type=int, default=0)
    ap.add_argument("--out", default="work/qa/tour")
    a = ap.parse_args()
    known = {line.split("\t")[0] for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()}
    if unknown := [s for s in a.scenes if s not in known]:
        ap.error(f"not in tools/debug/scenes.tsv (the game would show a black screen): {' '.join(unknown)}")
    roms =[r.split("=", 1) if "=" in r else (r, ORIG) for r in a.rom or ["orig"]]
    with ThreadPoolExecutor(a.jobs) as pool:
        states = dict(zip((n for n, _ in roms), pool.map(lambda r: base_state(*r), roms)))
        jobs = [(s, n, r, states[n], a) for s in a.scenes for n, r in roms]
        bad = [r for r in pool.map(one, jobs) if r[2]]
    for scene, name, rc in bad:
        print(f"FAILED {scene} {name}: {rc}, see {a.out}/{scene}_{name}/run.txt")
    if a.sheet:
        sheet(a, jobs)
    print(f"{len(jobs) - len(bad)}/{len(jobs)} runs ok, shots in {a.out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
