"""Independent translation reviews by the project's review agent (docs/decisions.md), several at a time.

    python -X utf8 tools/review.py batch NAME=b001,b002 [NAME=...] [--agent codex] [--jobs 5]
    python -X utf8 tools/review.py story [CHAPTER_FILE_STEM ...]          chapters from `batches.py chapters`
    python -X utf8 tools/review.py fixes REPORT.md [...]                  findings -> work/tl/fix_<name>.tsv for
                                                         `batches.py fix`; lines that fail a check are listed

The reviewer cannot be relied on to open files, so the prompt holds everything: brief, glossary, voices, route notes, text.
Reports: work/review/<name>.md (batch), work/qa/story/reports/<chapter>.md (story).
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
import wrap

ROOT = Path(__file__).resolve().parent.parent
REVIEW, STORY = ROOT / "work/review", ROOT / "work/qa/story"
ROUTES = {"AV01": "taikobo", "AV02": "yozen", "AV03": "nataku-hiko", "AV04": "nataku-hiko",
          "AV05": "sosho-finale", "AV06": "sosho-finale", "AV07": "sosho-finale", "AV09": "sosho-finale"}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def prompt(brief, text):
    routes = sorted({ROUTES[k] for k in ROUTES if f">> {k}_" in text})
    parts = [read(brief), "Everything you need is below; do not open files or run tools.",
             "# glossary.md\n" + read("glossary.md"), "# docs/style-reference.md\n" + read("docs/style-reference.md")]
    parts += [f"# docs/story/{r}.md (the glossary wins where the two differ)\n" + read(f"docs/story/{r}.md") for r in routes]
    return "\n\n".join(parts + ["# THE TEXT TO REVIEW\n" + text])


def run(agent, name, brief, text, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    done = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "review_agent.py", agent, "--out",
                           str(out)], input=prompt(brief, text).encode("utf-8"), capture_output=True, cwd=ROOT)
    if done.returncode or not out.exists():
        return f"{name}: FAILED ({done.returncode}) {done.stderr.decode('utf-8', 'replace')[-300:]}"
    report = out.read_text(encoding="utf-8")
    verdict = report.rsplit("Assessment", 1)[-1].strip()[:160].replace("\n", " ")
    return f"{name}: {len(rows(report))} findings; {verdict}"


def rows(report):
    """[(severity, id, problem, English)] of the tab-separated finding lines."""
    out, severity = [], None
    for line in report.splitlines():
        head = re.match(r"#+\s*(Critical|Important|Minor)", line)
        if head:
            severity = head[1]
        cells = line.strip().lstrip("-* ").replace("`", "").split("\t")
        if severity and len(cells) >= 3 and re.fullmatch(r"[A-Z][A-Z0-9_]*(\.[0-9a-f]+)+", cells[0]):
            out.append((severity, cells[0], cells[1], "\t".join(cells[2:]).strip()))
    return out


def fixes(paths):
    index, terms = batches.index(), batches.glossary()
    for path in map(Path, paths):
        serious, minor, unknown = [], [], []
        report = path.read_text(encoding="utf-8")
        if "Assessment" not in report:
            sys.exit(f"{path}: not a finished report")
        for severity, ident, problem, english in rows(report):
            if ident not in index:
                unknown.append(ident)
            else:  # a Minor comes with its finished line, too: apply it now instead of in a polish pass
                (minor if severity == "Minor" else serious).append(f"{ident}\t{english}")
        name = path.stem
        (ROOT / "work/tl").mkdir(exist_ok=True)
        good, bad, seen = [], [], set()
        for row in serious + minor:
            ident, english = row.split("\t", 1)
            if ident in seen:
                continue
            seen.add(ident)
            found = batches.problems(index[ident], wrap.flow(index[ident], english), terms)
            if found:
                bad.append(f"{row}\t{'; '.join(found)[:200]}")
            else:
                good.append(row)
        (ROOT / f"work/tl/fix_{name}.tsv").write_text("".join(r + "\n" for r in good), encoding="utf-8", newline="\n")
        (path.parent / f"{name}.bad.tsv").write_text("".join(r + "\n" for r in bad), encoding="utf-8", newline="\n")
        for row in bad:
            print("  BY HAND", row)
        print(f"{name}: {len(serious)} to fix, {len(minor)} minor" + (f", unknown ids {unknown}" if unknown else ""))


def main(argv):
    def option(name, default):
        if name in argv:
            k = argv.index(name)
            value = argv[k + 1]
            del argv[k:k + 2]
            return value
        return default
    agent, jobs = option("--agent", "codex"), int(option("--jobs", "5"))
    if not argv or argv[0] not in ("batch", "story", "fixes"):
        sys.exit(__doc__)
    if argv[0] == "fixes":
        return fixes(argv[1:])
    work = []
    if argv[0] == "batch":
        for spec in argv[1:]:
            name, names = spec.split("=")
            pairs = REVIEW / f"{name}.txt"
            batches.pairs(names.split(","), pairs)
            work.append((agent, name, "docs/reviewer-brief.md", pairs.read_text(encoding="utf-8"), REVIEW / f"{name}.md"))
    else:
        for path in sorted((STORY / "chapters").glob("*.txt")):
            if not argv[1:] or path.stem in argv[1:]:
                work.append((agent, path.stem, "docs/story-reviewer-brief.md", path.read_text(encoding="utf-8"),
                             STORY / "reports" / f"{path.stem}.md"))
    bad = 0
    with ThreadPoolExecutor(jobs) as pool:
        for line in pool.map(lambda w: run(*w), work):
            bad += "FAILED" in line
            print(line, flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
