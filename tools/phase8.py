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
MENUS = "work/qa/play/en_menus/"
CENTRED = ()  # (shot under work/qa/play/en_menus, box)
STEPS = {
    "smoke": SKILL + ["emu.py", "build/senkai_en.cue", "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt",
                      "--smoke"],
    "left": PY + ["tools/debug/qa.py", "left"],
    "japanese": PY + ["tools/debug/qa.py", "japanese"],
    "pictures": PY + ["tools/debug/pictures.py"],
    **{f"centred {shot}": SKILL + ["inkbox.py", MENUS + shot, *box] for shot, *box in CENTRED},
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
