"""Independent translation reviews by the project's review agent (docs/decisions.md), several at a time.

    python -X utf8 tools/review.py batch NAME=b001,b002 [NAME=...] [--agent codex] [--jobs 5]
    python -X utf8 tools/review.py story [CHAPTER_FILE_STEM ...]   the chapters whose report is not about their present
                                                         text (`batches.py chapters` writes them), or the ones named
    python -X utf8 tools/review.py verdicts [--check]    story reports -> qa_gate.py verdicts, one per chapter, and their
                                                         Minors -> docs/polish.md; exits 1 unless every report is
                                                         about the present text and says ok (--check writes nothing)
    python -X utf8 tools/review.py fixes REPORT.md [...]                  findings -> work/tl/fix_<name>.tsv for
                                                         `batches.py fix` (the movies': `movies.py fix`); lines that
                                                         fail a check are listed

The reviewer cannot be relied on to open files, so the prompt holds everything: brief, glossary, voices, route notes, text.
Reports: work/review/<name>.md (batch), work/qa/story/reports/<chapter>.md (story). A story report starts with the SHA-1
of the chapter file its reviewer read, so it can't pass a later text; the report it replaces goes to reports/old/.
Findings the project decided against, with the reason, are in docs/story-rulings.md: reviewers get that file, too.
"""
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
import movies
import wrap

ROOT = Path(__file__).resolve().parent.parent
REVIEW, STORY = ROOT / "work/review", ROOT / "work/qa/story"
# start of an id -> its route file; B, T and V are the movies of docs/re/movies.tsv
ROUTES = {"AV01": "taikobo", "AV02": "yozen", "AV03": "nataku-hiko", "AV04": "nataku-hiko",
          "AV05": "sosho-finale", "AV06": "sosho-finale", "AV07": "sosho-finale", "AV09": "sosho-finale",
          "B02": "taikobo", "T12": "sosho-finale"}
MOVIE = r"[BTV]\d\dA?-c?\d+"
STAMP = "chapter sha1: "


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def prompt(brief, text):
    routes = sorted({ROUTES[k] for k in ROUTES if re.search(f">> {k}[_-]", text)})
    parts = [read(brief), "Everything you need is below; do not open files or run tools.",
             "# glossary.md\n" + read("glossary.md"), "# docs/style-reference.md\n" + read("docs/style-reference.md")]
    if "story" in brief:
        parts.append("# docs/story-rulings.md\n" + read("docs/story-rulings.md"))
    parts += [f"# docs/story/{r}.md (the glossary wins where the two differ)\n" + read(f"docs/story/{r}.md") for r in routes]
    return "\n\n".join(parts + ["# THE TEXT TO REVIEW\n" + text])


def run(agent, name, brief, source, out):
    """source: the file under review. Its bytes are read once, so the stamp is about what the reviewer got."""
    out.parent.mkdir(parents=True, exist_ok=True)
    data, new = source.read_bytes(), out.with_suffix(".new")
    done = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "review_agent.py", agent, "--out",
                           str(new)], input=prompt(brief, data.decode("utf-8")).encode("utf-8"), capture_output=True, cwd=ROOT)
    if done.returncode or not new.exists():
        return f"{name}: FAILED ({done.returncode}) {done.stderr.decode('utf-8', 'replace')[-300:]}"
    report = new.read_text(encoding="utf-8")
    new.unlink()
    if out.exists() and out.parent.name == "reports":
        old = out.parent / "old"
        old.mkdir(exist_ok=True)
        out.replace(old / f"{out.stem}.{len(list(old.glob(out.stem + '.*'))) + 1}.md")
    out.write_text(f"{STAMP}{hashlib.sha1(data).hexdigest()}, reviewed by {agent}\n\n{report}", encoding="utf-8", newline="\n")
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
        if severity and len(cells) >= 3 and re.fullmatch(rf"[A-Z][A-Z0-9_]*(\.[0-9A-Fa-f]+)+|{MOVIE}", cells[0]):
            out.append((severity, cells[0], cells[1], "\t".join(cells[2:]).strip()))
    return out


def reviewed(chapter):
    """What keeps a chapter's report from passing: None, or a sentence."""
    report = STORY / "reports" / f"{chapter.stem}.md"
    text = report.read_text(encoding="utf-8") if report.exists() else ""
    if not text.startswith(STAMP + sha1(chapter)):
        return "no review of the present text"
    entries = re.search(r"## END - (\d+) entries", chapter.read_text(encoding="utf-8"))[1]
    said = re.sub(r"[*`_]", "", text.rsplit("Assessment", 1)[-1]).strip(" \n:#").lower() if "Assessment" in text else ""
    serious = [r for r in rows(text) if r[0] != "Minor"]
    if serious:
        return f"{len(serious)} Critical or Important findings"
    if not said.startswith("ok"):
        return f"the assessment is not ok: {said[:60]!r}"
    if not re.search(rf"\b{entries}\b", text.replace(",", "")):
        return f"the report does not say that all {entries} entries were read"
    return None


def verdicts(write):
    bad = 0
    for chapter in sorted((STORY / "chapters").glob("*.txt")):
        problem = reviewed(chapter)
        if problem:
            bad += 1
            print(f"{chapter.stem}: {problem}")
        elif write:
            subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "qa_gate.py", "verdict",
                            str(STORY / "reports" / f"{chapter.stem}.md"), str(STORY / "verdicts" / f"{chapter.stem}.tsv"),
                            "--polish", "docs/polish.md"],
                           check=True, cwd=ROOT, stdin=subprocess.DEVNULL)
    print(f"{bad} chapters without a passing review of their present text")
    return 1 if bad else 0


def fixes(paths):
    index = batches.index() | {r["id"]: {"id": r["id"], "box": "say", "jp": r["jp"]} for r in movies.cues()}
    terms = batches.glossary()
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
    if not argv or argv[0] not in ("batch", "story", "fixes", "verdicts"):
        sys.exit(__doc__)
    if argv[0] == "fixes":
        return fixes(argv[1:])
    if argv[0] == "verdicts":
        return verdicts("--check" not in argv)
    work = []
    if argv[0] == "batch":
        for spec in argv[1:]:
            name, names = spec.split("=")
            pairs = REVIEW / f"{name}.txt"
            batches.pairs(names.split(","), pairs)
            work.append((agent, name, "docs/reviewer-brief.md", pairs, REVIEW / f"{name}.md"))
    else:
        for path in sorted((STORY / "chapters").glob("*.txt")):
            if path.stem in argv[1:] or not argv[1:] and reviewed(path):
                work.append((agent, path.stem, "docs/story-reviewer-brief.md", path, STORY / "reports" / f"{path.stem}.md"))
    bad = 0
    with ThreadPoolExecutor(jobs) as pool:
        for line in pool.map(lambda w: run(*w), work):
            bad += "FAILED" in line
            print(line, flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
