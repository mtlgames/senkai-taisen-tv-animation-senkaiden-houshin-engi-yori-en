"""phase8.py: the proof that the build was looked at in the emulator (docs/status.json, phase 8). Exit 0 only when all pass:

    smoke         build/senkai_en.cue boots from cold
    left          every string was on the screen in a run of tools/debug/qa.py, or is listed in docs/text_unshown.tsv
    japanese      no run drew a Japanese character
    pictures      every redrawn picture was on the screen in English, or is listed in docs/pictures_unshown.tsv
    centred       the centred boxes stand in the middle (CENTRED below, measured with the skill's inkbox.py)
    verdicts      every contact sheet has a current "ok" from the reviewer (qa_gate.py), and the sheets are of this build

The runs themselves take about an hour (docs/re/debug.md, "QA runs"); this reads what they left in work/qa.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = [sys.executable, "-X", "utf8"]
SKILL = PY + ["tools/skill.py"]
RUNS = "work/qa/play/"
WHITE = ("--ink", "255,255,255")
CENTRED = (  # (shot, insides of the boxes, how to tell the ink): the middle of the text within 2 px of the box's middle
    ("en_menus/card01/key12.png", "10,44,300,32", "10,100,300,36"),                                 # chapter card
    ("en_menus/map_menu/key02.png", "22,21,70,15", "22,45,70,15", "22,69,70,15", *WHITE),           # plaques
    ("en_maps/map_01/02.png", "118,22,84,20", *WHITE),                                              # place sign
    ("en_maps/map_01/02_ask.png", "70,28,180,20", *WHITE),                                          # question at a door
)
STEPS = {
    "smoke": SKILL + ["emu.py", "build/senkai_en.cue", "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt",
                      "--smoke"],
    "left": PY + ["tools/debug/qa.py", "left"],
    "japanese": PY + ["tools/debug/qa.py", "japanese"],
    "pictures": PY + ["tools/debug/pictures.py"],
    **{f"centred {shot}": SKILL + ["inkbox.py", RUNS + shot, *box, "--tol", "4"] for shot, *box in CENTRED},
    "verdicts": SKILL + ["qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts"],
}


def run(name):
    done = subprocess.run(STEPS[name], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return done.returncode, (done.stdout + done.stderr).strip()


def main():
    failed = 0
    with ThreadPoolExecutor(4) as pool:
        for name, (code, text) in zip(STEPS, pool.map(run, STEPS)):
            failed += code != 0
            print(f"{'FAILED' if code else 'ok':7s}{name}: {text.splitlines()[-1] if text else ''}")
            if code:
                print(text[-2500:])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
