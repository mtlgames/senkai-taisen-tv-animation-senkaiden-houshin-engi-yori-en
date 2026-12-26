"""The movies' cue sheet, docs/re/movies.tsv: every spoken line, song line and burned-in text of STR/, timed and in English.

    python -X utf8 tools/movies.py              check it (exit 1 on a problem)
    python -X utf8 tools/movies.py fix FILE     put in the English of FILE (lines `id<TAB>English`), then check

Columns: id, file, kind, from, to (seconds), speaker, jp, en, note. Kinds:
    speech, song   the voice; subtitle in the band below the picture
    card           Japanese in the picture; English in the band above it
    none           a stretch without words; the note says what is heard. Every second or more outside the voiced cues needs
                   one (tools/listen.py shows what the recognisers hear there): two spoken lines were missed without it
    silent         one row per movie without words, so that the sheet lists all of them; the note says what is heard
A `?` after a speaker or in the note marks what the recording leaves open (docs/re/graphics.md says how it was heard).
"""
import sys
import textwrap
from pathlib import Path

import batches

ROOT = Path(__file__).resolve().parent.parent
SHEET, TREE = ROOT / "docs/re/movies.tsv", ROOT / "work/tree/STR"
HEAD = ["id", "file", "kind", "from", "to", "speaker", "jp", "en", "note"]
SECTORS = 150 * 2336  # bytes of one second at double speed
SHORTEST, LINE, LINES, SPEED = 1.0, 40, 2, 18  # seconds, letters, lines, letters per second


def cues():
    head, *lines = SHEET.read_text(encoding="utf-8").splitlines()
    assert head.split("\t") == HEAD, "movies.tsv: wrong header"
    return [dict(zip(HEAD, line.split("\t"), strict=True)) for line in lines]


def unheard(rows):
    """[(file, from, to)] of the stretches of SHORTEST or more that no speech, song or none row covers."""
    out, spans = [], {}
    for r in rows:
        if r["kind"] in ("speech", "song", "none"):
            try:
                spans.setdefault(r["file"], []).append((float(r["from"]), float(r["to"])))
            except ValueError:
                pass  # problems() reports it
    for file, found in spans.items():
        movie, last = TREE / file.removeprefix("STR/"), 0.0
        end = [(movie.stat().st_size / SECTORS,) * 2] if movie.exists() else []
        for a, b in sorted(found) + end:
            if round(a - last, 2) >= SHORTEST:
                out.append((file, last, a))
            last = max(last, b)
    return out


def problems(rows):
    out, terms, seen = [], batches.glossary(), set()
    last = {}  # (file, band) -> the cue before
    for r in rows:
        def bad(text):
            out.append(f"{r['id']}: {text}")
        if r["id"] in seen:
            bad("id twice")
        seen.add(r["id"])
        if r["kind"] in ("silent", "none") and not r["note"]:
            bad("no note on what is heard")
        if r["kind"] == "silent":
            continue
        if r["kind"] not in ("speech", "song", "card", "none"):
            bad(f"unknown kind {r['kind']!r}")
        try:
            start, end = float(r["from"]), float(r["to"])
        except ValueError:
            bad("no times")
            continue
        if r["kind"] == "none":
            continue
        if round(end - start, 2) < SHORTEST:
            bad(f"on screen for {end - start:.2f} s only")
        if not r["speaker"] and r["kind"] != "card":
            bad("no speaker")
        en = r["en"]
        if len(en) > SPEED * (end - start):
            bad(f"{len(en) / (end - start):.0f} letters a second")
        if len(textwrap.wrap(en, LINE)) > LINES:
            bad(f"more than {LINES} lines of {LINE} letters")
        out += [f"{r['id']}: {p}" for p in batches.problems({"id": r["id"], "box": "say", "jp": r["jp"]}, en, terms)
                if "px" not in p]
        band = r["file"], r["kind"] == "card"
        if band in last and start < last[band]:
            bad("starts before the cue above it ends")
        last[band] = end
        movie = TREE / r["file"].removeprefix("STR/")
        if movie.exists() and end > movie.stat().st_size / SECTORS + 0.1:
            bad("ends after the movie")
    out += [f"{file}: nothing said about {a:.2f}-{b:.2f} s" for file, a, b in unheard(rows)]
    if TREE.exists():
        files = {"STR/" + p.relative_to(TREE).as_posix() for p in TREE.rglob("*") if p.is_file()}
        out += [f"{f}: not in the sheet" for f in sorted(files - {r["file"] for r in rows})]
    return out


def chapter():
    """The sheet as a story-pass chapter."""
    text, count, file = [], 0, None
    for r in cues():
        if r["kind"] in ("silent", "none"):
            continue
        if r["file"] != file:
            file = r["file"]
            text.append(f"### {file}\n")
        who = f"{r['speaker'] or 'text in the picture'}{' (sung)' if r['kind'] == 'song' else ''}"
        text.append(f">> {r['id']} | {who} | {r['from']}-{r['to']} s | {r['jp']}\n   {r['en']}\n"
                    + (f"   note: {r['note']}\n" if r["note"] else ""))
        count += 1
    return "".join(text) + f"## END - {count} entries\n"


def fix(path):
    """Lines `id<TAB>English` into the sheet."""
    new = dict(line.split("\t")[:2] for line in Path(path).read_text(encoding="utf-8").splitlines() if line)
    rows = cues()
    unknown = new.keys() - {r["id"] for r in rows}
    if unknown:
        sys.exit(f"unknown ids: {sorted(unknown)}")
    for r in rows:
        r["en"] = new.get(r["id"], r["en"])
    text = "\n".join("\t".join(r[h] for h in HEAD) for r in [dict(zip(HEAD, HEAD)), *rows]) + "\n"
    SHEET.write_text(text, encoding="utf-8", newline="\n")


def main(argv):
    if argv[:1] == ["fix"]:
        fix(argv[1])
    rows = cues()
    bad = problems(rows)
    print("\n".join(bad))
    spoken = [r for r in rows if r["kind"] in ("speech", "song")]
    print(f"{len({r['file'] for r in rows})} movies, {len(spoken)} voiced cues in {len({r['file'] for r in spoken})} of them, "
          f"{sum(r['kind'] == 'card' for r in rows)} burned-in texts, {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
