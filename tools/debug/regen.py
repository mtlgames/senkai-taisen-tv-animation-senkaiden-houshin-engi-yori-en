"""The debug tool's one check: every scene from a cold boot, edited saves load, the string viewer shows strings.

    python -X utf8 tools/debug/regen.py [--rom build/senkai_en.cue] [--jobs 6] [--fresh]

States and proof shots land in work/states/. Scenes already proven with this ROM, warp script and row are skipped
(--fresh reruns all 419, about 15 minutes).
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools" / "debug"))
import save  # noqa: E402
import view  # noqa: E402

# Cold boot > title > load > slot 1 > yes > the field map (kind 1 script).
LOAD_ROUTE = ("2400 -;6 start;600 -;6 down;30 -;6 circle;400 -;6 circle;300 -;6 circle;300 -;6 up;30 -;6 circle;"
              "600 -;6 circle;300 -;6 circle;1500 -")
LOADED = "0x800CF67C=1"
CASES = {"case_base": [], "case_max": [(40, 99), (42, 99), (70, 99), (232, 99)]}


def run(*args):
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode


def base_card(rom, path):
    """A game-written card: warp to the save screen and mash circle."""
    out = ROOT / "work" / "qa" / "save"
    if run("tools/skill.py", "emu.py", rom, "--out", str(out), "--script", "tools/debug/warp.lua", "--var",
           "SCENE='main_11'", "--debugger", "--mash", "150", "--mash-key", "circle", "--frames", "12000"):
        raise SystemExit("could not make the base save")
    save.find((out / "memcard1.mcd").read_bytes(), 1)  # exits when nothing was written
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(out / "memcard1.mcd", path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=view.ROM)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args(argv)
    saves = ROOT / "work" / "saves"
    base = saves / "base.mcd"
    if not base.exists():
        base_card(a.rom, base)
    for name, variables in CASES.items():
        (saves / f"{name}.mcd").write_bytes(save.edit(base.read_bytes(), 1, variables))
    rc = run("tools/skill.py", "scene_states.py", "regen", "tools/debug/scenes.tsv", "--rom", a.rom,
             "--warp", "tools/debug/warp.lua", "--out", "work/states", "--jobs", str(a.jobs), "--debugger",
             "--sav-cases", "work/saves/case_*.mcd", "--sav-route", LOAD_ROUTE, "--sav-flag", LOADED,
             *([] if a.fresh else ["--resume"]))
    if rc:
        return rc
    # One line of its own script, one from another chunk, one from a MAIN script.
    ids = ["av10_003:0x8a", "av50_002:0x77", "main_08:0x117"]
    shown, out = view.view(ids, a.rom)
    print(f"string viewer: {len(shown)}/{len(ids)} shown, shots in {out}")
    return 0 if shown == ids else 1


if __name__ == "__main__":
    sys.exit(main())
