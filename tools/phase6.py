"""phase6.py: the proof that the translation is done (docs/status.json, phase 6). Exit 0 only when all of these pass:

    batches.py lint          every entry is translated, codes and glossary terms are right
    groups.py check          every string fits its box
    gfx.py check             every row of docs/re/graphics.tsv is redrawn or marked kept, and fits its archive
    movies.py                every movie is in docs/re/movies.tsv, every spoken line and caption timed and translated
    flow.py check            speakers and branches in script/flow.tsv are those of the scripts
    story chapters           work/qa/story/chapters is what the script and the cue sheet say now
    review.py verdicts       every chapter has a review report about exactly this text (SHA-1 in its first line), without
                             Critical or Important findings and with the assessment ok
    qa_gate.py check         the verdict files made from those reports are complete and current
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORY = ROOT / "work/qa/story"


def run(*args):
    done = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.returncode, (done.stdout + done.stderr).strip()


def chapters():
    with tempfile.TemporaryDirectory() as temp:
        code, text = run("tools/batches.py", "chapters", "--out", temp)
        if code:
            return code, text
        now, reviewed = ({p.name: p.read_bytes() for p in Path(d).glob("*.txt")} for d in (temp, STORY / "chapters"))
    stale = sorted(n for n in now.keys() | reviewed.keys() if now.get(n) != reviewed.get(n))
    return (1, "changed since the story pass: " + ", ".join(stale)) if stale else (0, f"{len(now)} chapters current")


def main():
    jobs = {
        "text lint": lambda: run("tools/batches.py", "lint"),
        "width gate": lambda: run("tools/groups.py", "check"),
        "graphics": lambda: run("tools/gfx.py", "check"),
        "movies": lambda: run("tools/movies.py"),
        "speakers and branches": lambda: run("tools/flow.py", "check"),
        "story text": chapters,
        "story reviews": lambda: run("tools/review.py", "verdicts", "--check"),
        "story verdicts": lambda: run("tools/skill.py", "qa_gate.py", "check", str(STORY / "manifest.tsv"),
                                      str(STORY / "verdicts")),
    }
    with ThreadPoolExecutor(len(jobs)) as pool:
        results = dict(zip(jobs, pool.map(lambda job: job(), jobs.values())))
    for name, (code, text) in results.items():
        print(f"{'FAILED' if code else 'ok':7s}{name}: {text[-1500:] if code else text.splitlines()[-1] if text else ''}")
    return 1 if any(code for code, _ in results.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
