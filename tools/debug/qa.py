"""Phase 8 runs: play scenes by themselves, log every text the game draws, and count which strings were shown.

    python -X utf8 tools/debug/qa.py play [SCENE ..] [--rom build/senkai_en.cue] [--name en] [--seeds 1,2] [--jobs 8]
                                          [--var "STAY=1"] [--keep]
    python -X utf8 tools/debug/qa.py view [--jobs 8]      the lines no scene showed, in the string viewer
    python -X utf8 tools/debug/qa.py maps [0 5 98]        every place sign and door question of the 35 maps
    python -X utf8 tools/debug/qa.py movies [STR/B/01]    every subtitle of the movies
    python -X utf8 tools/debug/qa.py menus [NAME ..]      the routes of tools/debug/menus.tsv, on the original disc, too
    python -X utf8 tools/debug/qa.py sheets             the pages of all runs as review sheets, in work/qa/tour/
    python -X utf8 tools/debug/qa.py left [--list]        strings no run has shown yet, by group; --list: their ids
    python -X utf8 tools/debug/qa.py japanese             Japanese the English build drew, with the run and shot

play warps to each scene (default: every av scene of scenes.tsv) and lets tools/debug/auto.lua page through it: one
shot per finished page. Runs lie in work/qa/play/<name>/<scene>_s<seed>/. A run is skipped when it was made with this
build and these scripts, so a killed round goes on where it stopped.
A string counts as shown when a page drew all of its text (names and rewards put in by code 0A may differ).
"""
import argparse
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]
import groups  # noqa: E402
import insert  # noqa: E402
import movies as sheet  # noqa: E402
import scripts  # noqa: E402
import subs  # noqa: E402
import textfmt  # noqa: E402
import tour  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import run_cmd, run_pool  # noqa: E402

PLAY = ROOT / "work" / "qa" / "play"
EN = "build/senkai_en.cue"
BLOCK = 60  # strings a viewer boot shows, about 40 s
# groups drawn in a window of the script engine: view.py shows them as the game does. The rest has its own screen; the
# ones a route shows only in part (menus.tsv has the screen, not every state of it) are proofread in the dialogue box.
VIEWED = ("say", "caption", "narration", "photo", "quiz", "battle_quote", "window2", "map_help", "pause", "choice",
          "save", "reward", "record", "skill_name", "skill_desc", "save_place", "item_name")
UNSHOWN = ROOT / "docs/text_unshown.tsv"  # id, reason: strings no run can bring on the screen
BOX_AREA = (0, 138, 320, 240)  # dialogue box with the name plate
FRAME_AT = (160, 168)  # on the upper edge of the dialogue box
CODES = re.compile(rb"\x1b[\x00-\x1f]|[\x00-\x1f]")


def scenes():
    lines = (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return [line.split("\t")[0] for line in lines]


def play(a):
    rom = tour.ORIG if a.rom == "orig" else a.rom
    state = tour.base_state(a.name, rom)
    known = scenes()
    names = a.scenes or [s for s in known if s.startswith("av")]
    if unknown := [s for s in names if s not in known]:
        raise SystemExit(f"not in tools/debug/scenes.tsv: {' '.join(unknown)}")
    jobs = [f"{s}_s{seed}" for s in names for seed in a.seeds.split(",")]
    code = b"".join((ROOT / "tools/debug" / f).read_bytes() for f in ("warp.lua", "auto.lua"))
    key = hashlib.sha1(code + tour.stamp(rom).encode() + repr((a.var, a.keep, a.frames)).encode()).hexdigest()
    base = PLAY / a.name

    def run(job):
        scene, seed = job.rsplit("_s", 1)
        out = base / job
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("*.png"):
            old.unlink()
        cmd = [sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "emu.py", str(ROOT / rom), "--out", str(out),
               "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/auto.lua"),
               "--debugger", "--stall", "60", "--state-in", str(state), "--frames", str(a.frames),
               "--var", f"SCENE='{scene}'", "--var", "WALK=0", "--var", "FROM_STATE=1", "--var", f"SEED={seed}"]
        for v in a.var + (["KEEP=1"] if a.keep else []):
            cmd += ["--var", v]
        return run_cmd(cmd, out / "run.txt", 300)

    result = run_pool(jobs, run, workers=a.jobs, key=lambda j: key, marker=lambda j: base / j / "done")
    for job, how in result.items():
        if how.startswith("FAIL"):
            print(f"{job}: {how}, see {base / job / 'run.txt'}")
    print(Counter(how.split()[0] for how in result.values()), base)
    return 1 if any(how.startswith("FAIL") for how in result.values()) else 0


def pages(run):
    """[(shot or None for a repeated page, [(address, bytes)])] of one run."""
    out, now = [], []
    log = run / "log.txt"
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines() if log.is_file() else []:
        word = line.split()
        if word[:1] == ["DRAW"] and len(word) == 3:
            now.append((int(word[1], 16), bytes.fromhex(word[2])))
        elif word[:1] in (["PAGE"], ["REPEAT"]):
            out.append((word[1] if word[0] == "PAGE" else None, now))
            now = []
    return out + ([(None, now)] if now else [])


def plain(raw):
    """Drawn bytes without control codes and spaces: what two ways of drawing a text have in common."""
    return CODES.sub(b"", raw).replace(b"\\m", b"").replace(b" ", b"").replace(b"\x81\x40", b"")


def parts(text):
    """The pieces of a script text that must all have been drawn: one a page and around an inserted text (0A: a hero's
    name, an item), with \\0 where the program puts in a %s before it draws."""
    pages = re.split(r"\[04\]|\[0a [^\]]*\]|\[\\m\]", re.sub(r"%-?\d*[sd]", "\0", text))
    pages = [re.sub(r"\[(?:0[1-9]|1[0-9a-f])[^\]]*\]", "", page) for page in pages]  # pauses, places, colours
    return [p for p in (b"\0".join(plain(textfmt.encode(t)) for t in page.split("\0")) for page in pages) if p.strip(b"\0")]


def all_runs():
    return sorted(p.parent for p in PLAY.rglob("log.txt") if not p.relative_to(PLAY).parts[0].startswith("jp"))


def pieces(drawn):
    """The texts of one page: strings drawn whole, and letters drawn one by one up to a 1B 00."""
    out, letters = [], b""
    for _, raw in drawn:
        if len(raw) > 2 or raw[:1] == b"\x1b":
            out += [letters, plain(raw)]
            letters = b""
        else:
            letters = (letters + plain(raw)).replace(b"\\m", b"")
    return [p for p in [*out, letters] if p]


def shown():
    """{(group, English)} that a run drew in full."""
    texts = defaultdict(list)
    for e in insert.load().values():
        texts[groups.group(e), e["en"]].append(e["id"])
    drawn = [page for run in all_runs() for _, page in pages(run)]
    blob = b"\n".join(b"".join(plain(raw) for _, raw in page).replace(b"\\m", b"") for page in drawn)
    single = {p for page in drawn for p in pieces(page)}
    lines = b"\n".join(single)

    def found(need):
        if any(b"\0" in part for part in need):
            return all(re.search(b"(?m)^" + b"[^\\n]{1,32}".join(map(re.escape, part.split(b"\0"))) + b"$", lines)
                       for part in need)
        if sum(map(len, need)) >= 16:
            return all(part in blob for part in need)
        # a short label must be a piece of its own (or its end): it would be found inside any sentence
        if len(need) == 1:
            return need[0] in single
        return all(part in single or (b"\n" + part) in lines or (part + b"\n") in lines for part in need)

    seen = {key for key in texts if found(parts(key[1].replace("(C) ", insert.COPYRIGHT)))}
    return seen, texts


def left(a):
    seen, texts = shown()
    total, missing = Counter(g for g, _ in texts), Counter(g for g, en in texts if (g, en) not in seen)
    for g, n in total.most_common():
        print(f"{g:15s}{n - missing[g]:6d} of {n:5d} shown")
    waived = {line.split("\t")[0] for line in UNSHOWN.read_text(encoding="utf-8").splitlines()[1:]}
    open_ = [key for key, ids in texts.items() if key not in seen and not waived & set(ids)]
    print(f"{sum(missing.values())} of {len(texts)} distinct strings not shown, {len(open_)} of them not in "
          f"{UNSHOWN.relative_to(ROOT).as_posix()}")
    if a.list:
        for key in open_:
            print(key[0], texts[key][0], len(texts[key]), json.dumps(key[1], ensure_ascii=False), sep="\t")
    return 1 if open_ else 0


def view(a):
    """Show what no scene showed in the game's own text windows, BLOCK strings a boot."""
    base = PLAY / f"{a.name}_view"
    if base.is_dir():  # first: pages of the last round would count as shown below
        for old in list(base.glob("*/run000/*.png")) + list(base.glob("*/run000/log.txt")):
            old.unlink()
    seen, texts = shown()
    todo = [ids[0] for (g, en), ids in texts.items() if g in VIEWED and (g, en) not in seen]
    entries = insert.load()
    todo.sort(key=lambda i: groups.group(entries[i]) == "photo")  # last: these labels stay on the screen
    tour.base_state(Path(a.rom).stem, a.rom)  # before the runs share it
    blocks = {f"b{n:03d}": todo[n * BLOCK:(n + 1) * BLOCK] for n in range(-(-len(todo) // BLOCK))}

    def run(job):
        (base / job).mkdir(parents=True, exist_ok=True)
        return run_cmd([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/view.py"), *blocks[job], "--rom", a.rom,
                        "--tree", str(ROOT / "work/en"), "--out", str(base / job), "--fast"], base / job / "run.txt", 300)

    result = run_pool(blocks, run, workers=a.jobs)
    for job, how in result.items():
        if how != "ok":
            print(f"{job}: {how}, see {base / job / 'run.txt'}")
    print(f"{len(todo)} strings in {len(blocks)} blocks")
    return 1 if any(how != "ok" for how in result.values()) else 0


def emu(rom, state, out, *args):
    """One run of warp.lua with auto.lua logging what is drawn. Returns emu.py's exit code."""
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    start = ["--state-in", str(state), "--var", "FROM_STATE=1"] if state else []
    cmd = [sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "emu.py", str(ROOT / rom), "--out", str(out),
           "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/auto.lua"),
           "--debugger", "--stall", "60", "--var", "WATCH=1", "--var", "WALK=0", *start, *args]
    return run_cmd(cmd, out / "run.txt", 300)


# script instructions that enter map N at x, y like the test menu does (docs/re/debug.md)
ENTER_MAP = ("76 2100 0e01 00 01000000 76 2100 0701 00 00000000 76 2100 0001 00 {map} 76 2100 2c01 00 00000000 "
             "76 2100 0101 00 {x} 76 2100 0201 00 {y} 76 2100 0301 00 {place} 68 0500 0100 {id} 17 0100 ff7f")
MAPS_HOST = "av21_001"
ISLES = (21, 23, 25, 26)  # the hero jumps from isle to isle, and the labels are those of the isles in reach
WORLD = 98  # the world map: it starts the next scene by itself; the scenes show it


def map_points():
    """{map: [(number of the place, x, y, type)]}: a point inside every place that has a spot on its map."""
    out = {}
    for number, _, data, _ in scripts.maps(textfmt.TREE / textfmt.MAPS):
        body = data[4:]
        found = [start for start, _, e in textfmt.map_entries(body, f"AMAP.{number:02x}") if e["box"] == "place"]
        for n, start in enumerate(found):
            kind, _, _, _, _, x, y, w, h = struct.unpack_from("<9h", body, start - 34)
            if w > 0 and h > 0 and (x, y) != (0, 0):
                out.setdefault(number, []).append((f"{n:02d}", 8 * x + 4 * w, 8 * y + 4 * h, kind & 0x7FFF))
    return out


def maps(a):
    """Every place sign of the 35 maps, and the question at each door: the hero is put there."""
    rom = tour.ORIG if a.rom == "orig" else a.rom
    state = tour.base_state("orig" if a.rom == "orig" else a.name, rom)
    points = map_points()
    base = PLAY / f"{a.name}_maps"
    numbers = [int(s) for s in a.scenes] or sorted(set(points) - {WORLD})
    jobs = {}
    for n in numbers:
        for group in [[s] for s in points[n]] if n in ISLES else [points[n]]:
            jobs[f"map_{n:02d}_{group[0][0]}" if n in ISLES else f"map_{n:02d}"] = n, group

    def run(job):
        number, spots = jobs[job]
        inject = ENTER_MAP.format(map=struct.pack("<I", number).hex(), id=struct.pack("<H", number).hex(),
                                  x=struct.pack("<I", spots[0][1]).hex(), y=struct.pack("<I", spots[0][2]).hex(),
                                  place=struct.pack("<I", int(spots[0][0])).hex())
        table = "{" + ",".join('{"%s",%d,%d,%d}' % s for s in spots) + "}"
        out = base / job
        code = emu(rom, state, out, "--var", f"SCENE='{MAPS_HOST}'", "--var", f"INJECT='{inject}'",
                   "--var", f"MAP_POINTS={table}", "--frames", str(2500 + 330 * len(spots)))
        return code or (0 if len(list(out.glob("[0-9][0-9].png"))) == len(spots) else 9)

    result = run_pool(jobs, run, workers=a.jobs)
    for job, how in result.items():
        if how != "ok":
            print(f"{job}: {how}, see {base / job / 'run.txt'}")
    print(Counter(result.values()), sum(len(points[n]) for n in numbers), "places", base)
    return 1 if any(how != "ok" for how in result.values()) else 0


def movies(a):
    """Every subtitle of the movies: script instruction 44 starts the movie, a shot in the middle of each cue."""
    numbers = {name: n for n, name in reversed(list(enumerate(subs.names((textfmt.TREE / textfmt.EXE).read_bytes()))))}
    cues = defaultdict(list)
    for row in sheet.cues():
        if row["en"]:
            cues[row["file"]].append((row["id"], int((float(row["from"]) + float(row["to"])) / 2 * subs.FPS)))
    wanted = [name for name in cues if not a.scenes or name in a.scenes]
    state = tour.base_state(a.name, a.rom)
    base = PLAY / f"{a.name}_movies"

    def run(name):
        rows = sorted(cues[name], key=lambda c: c[1])
        out = base / name.replace("/", "_")
        table = "{" + ",".join('{"%s",%d}' % c for c in rows) + "}"
        code = emu(a.rom, state, out, "--var", f"SCENE='{MAPS_HOST}'", "--var", f"INJECT='44 0000 {numbers[name]:02x}'",
                   "--var", f"MOVIE_CUES={table}", "--frames", str(1800 + rows[-1][1] * 60 // subs.FPS))
        return code or (0 if len([p for p in out.glob("*.png") if p.stem != "final"]) == len(rows) else 9)

    result = run_pool(wanted, run, workers=a.jobs)
    for job, how in result.items():
        if how != "ok":
            print(f"{job}: {how}, see {base / job.replace('/', '_') / 'run.txt'}")
    print(Counter(result.values()), sum(len(cues[n]) for n in wanted), "subtitles")
    return 1 if any(how != "ok" for how in result.values()) else 0


def menus(a):
    """The routes of tools/debug/menus.tsv on the English and the original disc: a shot per key press."""
    rows = [line.split("\t") for line in (ROOT / "tools/debug/menus.tsv").read_text(encoding="utf-8").splitlines()
            if line and line[0] != "#"]
    many = []
    for row in rows:  # "3-42" in a name: one route per number, with $N / $H (two hex digits) for it in the other columns
        span = re.search(r"(\d+)-(\d+)$", row[0])
        for n in range(int(span[1]), int(span[2]) + 1) if span else [None]:
            many.append(row if n is None else [row[0][:span.start()] + f"{n:02d}"] + [
                c.replace("$N", str(n)).replace("$H", f"{n:02x}") for c in row[1:]])
    rows = [r for r in many if r[0] in a.scenes or re.sub(r"\d+$", "", r[0]) in a.scenes
            or not a.scenes and (r[0] in ATTACKS or not r[0].startswith("attack"))]
    roms = {a.name: a.rom, **({} if a.keep else {"jp": tour.ORIG})}  # --keep: no original beside it
    states = {name: tour.base_state("orig" if name == "jp" else name, rom) for name, rom in roms.items()}
    jobs = {f"{name}_menus/{r[0]}": (name, r) for r in rows for name in roms if name != "jp" or "SWAP=" not in r[3]}
    places, original = {}, (textfmt.TREE / textfmt.EXE).read_bytes()
    entries = insert.load()
    insert.program(original, {i: groups.layout(e, e["en"]) for i, e in entries.items()}, insert.Report(), places)
    refs = insert.references(original)

    def swap(names):
        """The Lua variables that show every string of these groups in turn: through the tables of pointers to them, or
        where the game draws them when code has the address."""
        pointers, drawn = [], []
        for name in names.split(","):
            found = [i for i, e in entries.items() if i in places and groups.group(e) == name]
            to = ",".join(map(str, dict.fromkeys(places[i] for i in found)))
            words = [textfmt.EXE_BASE + ref[1] for i in found for ref in refs.get(textfmt.EXE_BASE + int(i[4:], 16), [])
                     if ref[0] == "word"]
            if len(words) >= len(found):
                pointers.append("{at={%s},to={%s}}" % (",".join(map(str, words)), to))
            else:
                drawn.append("{%s}" % to)
        out = []
        for lua, kinds in (("POINTERS", pointers), ("SWAP", drawn)):
            out += ["--var", f"{lua}={{{','.join(kinds)}}}"] if kinds else []
        return out

    def run(job):
        name, (_, scene, keys, extra, _) = jobs[job]
        keys = re.sub(r"\(([^)]*)\)x(\d+)", lambda m: ";".join([m[1]] * int(m[2])), keys)
        args = ["--var", f"MENU='{keys}'", "--frames", str(1500 + sum(int(n) for n in re.findall(r"(\d+) ", keys)))]
        for item in filter(None, extra.split(" | ")):  # POKE='..', INJECT='..', SWAP=group,group, sav=FILE
            args += (["--sav", str(ROOT / item[4:])] if item.startswith("sav=") else
                     swap(item[5:]) if item.startswith("SWAP=") else ["--var", item])
        args += ["--var", "BOOT=1"] if scene == "boot" else ["--var", f"SCENE='{scene}'"]
        code = emu(roms[name], None if scene == "boot" else states[name], PLAY / job, *args)
        return code or (0 if len(list((PLAY / job).glob("key*.png"))) == len(re.findall(r"\d+ ", keys)) else 9)

    result = run_pool(jobs, run, workers=a.jobs)
    for job, how in result.items():
        if how != "ok":
            print(f"{job}: {how}, see {PLAY / job / 'run.txt'}")
    print(Counter(result.values()))
    return 1 if any(how != "ok" for how in result.values()) else 0


def order(run):
    return run.parent.name.endswith("_view"), run.parent.name, run.name, run.as_posix()


def pack(folder, name, images, cols, rows):
    """Sheets of cols x rows pictures: folder/name_000.png and on. Returns their number."""
    from PIL import Image
    if not images:
        return 0
    folder.mkdir(parents=True, exist_ok=True)
    w, h = images[0].size
    for n in range(0, len(images), cols * rows):
        part = images[n:n + cols * rows]
        page = Image.new("RGB", (cols * (w + 4), -(-len(part) // cols) * (h + 4)), "magenta")
        for i, image in enumerate(part):
            page.paste(image, (i % cols * (w + 4), i // cols * (h + 4)))
        page.save(folder / f"{name}_{n // (cols * rows):03d}.png")
    return -(-len(images) // (cols * rows))


# routes of menus.tsv that page through one list: only this part of the frame, and only the shots that show a text
MENU_CROPS = {"prep_all": ((0, 0, 320, 240), 2), "battle_names": ((0, 90, 320, 240), 1),
              "battle_items": ((0, 80, 160, 180), 1), "save_places": ((0, 40, 320, 230), 1)}
MENU_LAST = {"card": 12, "list": 19}  # routes that end in one picture: the shot that has it
ATTACKS = {"attack10": range(16, 50), "attack11": range(16, 50), "attack15": range(24, 36),
           "attack24": range(14, 40), "enemy_wind": range(24, 72)}  # the special attacks with words in the picture (graphics/battle.py), and when


def menu_sheets(name, out):
    """One route on the build, and the same shots of the original under the same sheet names in work/qa/sheets_jp."""
    from PIL import Image, ImageChops
    run = PLAY / "en_menus" / name
    twin = PLAY / "jp_menus" / name
    kind = re.sub(r"\d+$", "", name)
    box, step = MENU_CROPS.get(name, ((0, 0, 320, 240), 1))
    shots = sorted(run.glob("key*.png"), key=lambda p: int(p.stem[3:]))[::step]
    if name in ATTACKS:
        shots = [run / f"key{n:02d}.png" for n in ATTACKS[name]][::2]
    if kind in MENU_LAST:
        shots = shots[MENU_LAST[kind] - 1:][:1] or shots[-1:]
    kept, last = [], None
    for path in shots:
        image = Image.open(path).convert("RGB").resize((320, 240)).crop(box)
        if last is None or sum(ImageChops.difference(image, last).convert("L").histogram()[24:]) > 60:
            kept.append((path.name, image))
            last = image
    double = [(shot, image.resize((image.width * 2, image.height * 2), Image.NEAREST)) for shot, image in kept]
    if kind in MENU_LAST:
        return kind, [image for _, image in double]
    rows = max(1, 1456 // (double[0][1].height + 4))
    pack(out / "menus", name, [image for _, image in double], 2, rows)
    if twin.is_dir() and box == (0, 0, 320, 240):
        pairs = [Image.open(twin / shot).convert("RGB").resize((640, 480), Image.NEAREST) for shot, _ in double
                 if (twin / shot).is_file()]
        if len(pairs) == len(double):
            pack(ROOT / "work/qa/sheets_jp/menus", name, pairs, 2, rows)
    return name, []


def sheets(a):
    """Everything the runs had on screen, for the reviewers, in work/qa/sheets:
    text     every distinct page as a crop of its text box, doubled, 16 a sheet
    scenes   whole frames of each scene, where the picture above the box changed or no box was open
    maps     every place sign, every distinct question at a door
    menus    the routes of menus.tsv (sheets_jp/menus: the original's)
    movies   every subtitle"""
    from PIL import Image, ImageChops
    out = ROOT / "work/qa/sheets"
    for base in (out, ROOT / "work/qa/sheets_jp"):
        for old in base.glob("*/*.png"):
            if old.parent.name != "pictures":  # tools/debug/pictures.py makes those
                old.unlink()
    lone, count = defaultdict(list), 0
    for run in sorted(p for p in (PLAY / "en_menus").iterdir() if p.name in ATTACKS or not p.name.startswith("attack")):
        kind, images = menu_sheets(run.name, out)
        lone[kind] += images
    for kind, images in lone.items():
        pack(out / "menus", kind, images, 2, 3)
    signs, asked, questions = [], [], set()
    for path in sorted((PLAY / "en_maps").glob("*/*.png")):
        image = Image.open(path).convert("RGB")
        if path.stem.endswith(("_ask", "_no")):
            image = image.crop((0, 60, 320, 180))
            if image.tobytes() not in questions:
                questions.add(image.tobytes())
                asked.append(image.resize((640, 240), Image.NEAREST))
        elif re.fullmatch(r"\d\d", path.stem):
            signs.append(image.resize((640, 480), Image.NEAREST))
    pack(out / "maps", "sign", signs, 2, 3)
    pack(out / "maps", "door", asked, 2, 6)
    pack(out / "movies", "movie", [Image.open(p).convert("RGB").resize((640, 480), Image.NEAREST)
                                   for p in sorted((PLAY / "en_movies").glob("*/*-*.png"))], 2, 3)
    crops, frames, seen, looks = defaultdict(list), defaultdict(list), set(), []
    played = ("en", "en_name", "en_view")  # en_name: the hero has the widest name
    labels = {"view_" + e["id"].replace(".", "_") for e in insert.load().values()
              if groups.group(e) == "photo"}  # file numbers of the picture browser ("AV053_01"), outside the text box
    for run in sorted((r for r in all_runs() if r.relative_to(PLAY).parts[0] in played), key=order):
        viewer = run.parent.parent.name.endswith("_view")
        scene = "view" if viewer else re.sub(r"_s\d+$", "", run.name)
        if viewer:
            shots = [(p.stem, p.stem) for p in sorted(run.glob("view_*.png")) if p.stem not in labels]
        else:
            shots = [(shot, b" ".join(plain(raw) for _, raw in drawn)) for shot, drawn in pages(run) if shot]
        for shot, key in shots:
            if key in seen:
                continue
            seen.add(key)
            image = Image.open(run / f"{shot}.png").convert("RGB")
            if image.size != (320, 240):
                frames[scene[:4]].append(image.resize((320, 240)))
                continue
            boxed = image.getpixel(FRAME_AT)[2] > 60 and image.crop(BOX_AREA).getextrema() != ((0, 0),) * 3
            if boxed:
                crops[scene[:4]].append(image.crop(BOX_AREA).resize((640, 204), Image.NEAREST))
            if viewer and boxed:
                continue
            top = image.crop((0, 0, 320, 138)).resize((64, 28)).convert("L")
            alike = boxed and any(sum(ImageChops.difference(top, t).histogram()[24:]) < 180 for t in looks)
            if not alike:
                looks.append(top)
                frames[scene[:4]].append(image)
    for folder, pictures, cols, rows in (("text", crops, 2, 8), ("scenes", frames, 4, 4)):
        for name, images in pictures.items():
            pack(out / folder, name, images, cols, rows)
    for folder in sorted(p for p in out.iterdir() if p.is_dir()):
        n = len(list(folder.glob("*.png")))
        count += n
        print(f"{folder.name}: {n} sheets")
    print(count, "sheets in", out)
    return 0


def japanese(a):
    found = defaultdict(list)
    for run in all_runs():
        for shot, drawn in pages(run):
            for address, raw in drawn:
                text = raw.decode("cp932", "replace").replace("鶚", "").replace("黜", "")  # heart and copyright sign
                if textfmt.JAPANESE.search(text):
                    found[text].append(f"{run.parent.name}/{run.name}/{shot}@{address:08x}")
    for text, where in sorted(found.items(), key=lambda kv: -len(kv[1])):
        print(len(where), repr(text), where[0], sep="\t")
    return 1 if found else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["play", "view", "maps", "movies", "menus", "left", "japanese", "sheets"])
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--rom", default=EN, help="or orig; give it a --name starting with jp")
    ap.add_argument("--name", default="en")
    ap.add_argument("--seeds", default="1")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--frames", type=int, default=30000)
    ap.add_argument("--var", action="append", default=[])
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    return {"play": play, "view": view, "maps": maps, "movies": movies, "menus": menus, "left": left,
            "japanese": japanese, "sheets": sheets}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
