"""check.py: the one-command check (the pre-commit hook runs it): every test module under tests/ and the text lint.

The modules run side by side, four at a time; the output of a failed one is shown whole.
"""
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(job):
    name, args = job
    start = time.time()
    done = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(f"{'ok' if done.returncode == 0 else 'FAILED':7s}{name} ({time.time() - start:.0f} s)", flush=True)
    return name, done


def main():
    jobs = [(p.stem, ["-m", "unittest", f"tests.{p.stem}"]) for p in sorted((ROOT / "tests").glob("test_*.py"))]
    assert jobs, "no tests found"
    jobs.append(("text lint", ["tools/batches.py", "check"]))
    with ThreadPoolExecutor(4) as pool:
        failed = [(name, done) for name, done in pool.map(run, jobs) if done.returncode]
    for name, done in failed:
        print(f"\n==== {name}\n{done.stdout}{done.stderr}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
