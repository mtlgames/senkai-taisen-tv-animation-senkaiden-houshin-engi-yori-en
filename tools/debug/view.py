"""String viewer: show strings from any file in the game's own dialogue box.

A string id is FILE:0xOFFSET: a scene of scenes.tsv (offset of a text op in that script; av10_003, main_08) or a file
under work/tree (offset of the text itself, e.g. SLPS_027.36:0xb7000). The text is read from --tree and written over
the host scene's script (tools/debug/warp.lua), so build trees show their own text.

    python -X utf8 tools/debug/view.py av10_003                       # list the script's string ids
    python -X utf8 tools/debug/view.py av10_003 all                   # show them; shots in work/qa/view
    python -X utf8 tools/debug/view.py main_08:0x106 av50_002:0x79    # any mix of ids
    python -X utf8 tools/debug/view.py AV01_02.0a.0a5a EXE.0054a4     # ids of script/: the English, else the Japanese
    python -X utf8 tools/debug/view.py "=Any text[nl]in script notation" "@Speaker=with a name box" "2=in window 2"
        [--rom build/senkai_en.cue] [--tree DIR] [--host av10_003] [--out DIR] [--fast]

--fast starts from tour.py's saved walk of the same build instead of a cold boot.
"""
import argparse
import functools
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import groups  # noqa: E402
import insert  # noqa: E402
import scripts  # noqa: E402
import textfmt  # noqa: E402

ROM = "rom/Senkai Taisen - TV Animation Senkaiden Houshin Engi yori (Japan).cue"
SCENE = re.compile(r"(av\d\d_\d\d\d|main_\d\d)$")
TYPED = re.compile(r"(\d|@[^=]*)?=")  # the text itself, not an id
PAGE = b"\x1b\x01\x1b\x04"  # wait for the button, clear: scripts do this with instructions after the text
ROOM = 0x3000 # bytes of the host's script buffer the strings may take in one boot


def chunk(scene, tree):
    """The bytes of one scene's script, from its chunk start."""
    if scene.startswith("main_"):
        n = int(scene[5:])
        return (Path(tree) / "SCP" / "MAIN" / ("SED.BIN" if n == 18 else f"S{n:02d}.BIN")).read_bytes()
    kind, index = int(scene[2:4]), int(scene[5:])
    path = Path(tree) / "SCP" / str(kind // 10) / f"AV{kind // 10:02d}_{kind % 10:02d}.BIN"
    for i, _, data, _ in scripts.chunks(path):
        if i == index:
            return data
    raise SystemExit(f"no chunk {scene}")


def text_ops(data):
    """Offsets of the inline text ops: 0F, mask 0005, arg0 1 (line) or 4 (speaker), arg1 = text offset - 4."""
    found = []
    for m in re.finditer(rb"\x0f\x05\x00[\x01\x04]\x00", data):
        at = m.start()
        if at + 7 < len(data) and struct.unpack_from("<H", data, at + 5)[0] == at + 3:
            found.append(at)
    return found


@functools.lru_cache(None)
def entries(stem):
    return {e["id"]: e for path in textfmt.SCRIPT.rglob(f"{stem}.json")
            for e in json.loads(path.read_text(encoding="utf-8"))}


def entry(ident):
    """The entry of script/ with this id."""
    found = entries(ident.split(".")[0]).get(ident)
    if not found:
        raise SystemExit(f"no entry {ident} in script/")
    return found


def window(ident):
    """The Lua field for a string outside the dialogue box (window 1)."""
    if re.match(r"\d=", ident):
        return f", window={ident[0]}"
    if TYPED.match(ident) or ":" in ident:
        return ""
    found = re.match(r"win0[ef]_(\d)", entry(ident)["box"])
    return f", window={found[1]}" if found else ""


def text(ident, tree):
    """The string of one id, ending in 1B 00."""
    if TYPED.match(ident):
        return textfmt.encode(ident.partition("=")[2]) + PAGE + b"\x1b\x00"
    if ":" not in ident:
        e = entry(ident)
        return textfmt.encode(groups.layout(e, e["en"]) or e["jp"]) + PAGE + b"\x1b\x00"
    name, offset = ident.rsplit(":", 1)
    offset = int(offset, 16)
    if SCENE.match(name):
        data = chunk(name, tree)
        offset += 7
    else:
        data = (Path(tree) / name).read_bytes()
    ends = [e for e in (data.find(b"\x1b\x00", offset), data.find(b"\x00", offset)) if e >= 0]
    end = min(ends)
    end = end - 1 if data[end - 1:end + 1] == b"\x1b\x00" else end
    return data[offset:end] + b"\x1b\x00"


@functools.lru_cache(None)
def plates():
    """{Japanese name: English name} of the name plates."""
    out = {}
    for path in textfmt.SCRIPT.rglob("*.json"):
        for e in json.loads(path.read_text(encoding="utf-8")):
            if e["box"] == "name" and e["en"]:
                out[textfmt.TOKEN.sub("", e["jp"])] = textfmt.TOKEN.sub("", e["en"])
    return out


def speaker(ident):
    """The Lua field for the name box: of an "@Name=text" id, or of a line of script/ whose speaker is known."""
    if ident[0] == "@":
        name = ident[1:].partition("=")[0]
    elif TYPED.match(ident) or ":" in ident:
        return ""
    else:
        e = entry(ident)
        name = plates().get(e.get("speaker")) if e["box"] == "say" else None
    if not name:
        return ""
    return f', "{(PAGE[2:] + textfmt.encode(name)).hex()}1b00", {insert.name_cells(name)}'


def batches(items):
    batch, size = [], 0
    for ident, raw in items:
        if batch and size + len(raw) + 7 > ROOM:
            yield batch
            batch, size = [], 0
        batch.append((ident, raw))
        size += len(raw) + 7
    if batch:
        yield batch


def view(idents, rom=ROM, tree=ROOT / "work" / "tree", host="av10_003", out=None, fast=False):
    """Show the strings, one boot per ROOM bytes. Returns (ids shown, output directory)."""
    out = Path(out or ROOT / "work" / "qa" / "view")
    start, frames = [], 12000
    if fast:
        import tour
        state = tour.base_state(Path(rom).stem.replace(" ", "_")[:24], rom)
        start, frames = ["--state-in", str(state), "--var", "WALK=0", "--var", "FROM_STATE=1"], 2500
    shown = []
    for n, batch in enumerate(batches([(i, text(i, tree)) for i in idents])):
        run = out / f"run{n:03d}"
        run.mkdir(parents=True, exist_ok=True)
        (run / "log.txt").unlink(missing_ok=True)
        for old in run.glob("view_*.png"):
            old.unlink()
        names = {i: f"text{k}" if TYPED.match(i) else re.sub(r"[^\w]", "_", i) for k, (i, _) in enumerate(batch)}
        data = run / "strings.lua"
        data.write_text("VIEW = {\n" + "".join(f'{{"{names[i]}", "{raw.hex()}"{speaker(i)}{window(i)}}},\n' for i, raw in batch)
                        + "}\n", encoding="utf-8")
        rc = subprocess.run(
            [sys.executable, "-X", "utf8", str(ROOT / "tools" / "skill.py"), "emu.py", rom, "--out", str(run),
             "--script", str(data), "--script", "tools/debug/warp.lua", "--var", f"SCENE='{host}'", "--debugger",
             "--script", "tools/debug/auto.lua", "--var", "WATCH=1",  # logs what is drawn, tells when a page is typed
             "--var", "VIEW_WAIT=240",  # a three-line box takes longer than 90 frames to type out
             *start, "--frames", str(frames + 900 * len(batch))],
            cwd=ROOT).returncode
        if rc:
            raise SystemExit(f"emu.py exit {rc}, see {run / 'log.txt'}")
        log = (run / "log.txt").read_text(encoding="utf-8", errors="replace")
        if "VIEW done" in log:  # every string was opened and paged through
            shown += [i for i, _ in batch if f"VIEW {names[i]} frame" in log]
    return shown, out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--rom", default=ROM)
    ap.add_argument("--tree", default=str(ROOT / "work" / "tree"))
    ap.add_argument("--host", default="av10_003")
    ap.add_argument("--out")
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args(argv)
    idents = a.ids
    if SCENE.match(idents[0]):
        found = [f"{idents[0]}:{o:#x}" for o in text_ops(chunk(idents[0], a.tree))]
        if idents[1:] != ["all"]:
            print(f"{len(found)} strings:", " ".join(found))
            return 0
        idents = found
    shown, out = view(idents, a.rom, a.tree, a.host, a.out, a.fast)
    print(f"{len(shown)}/{len(idents)} shown, shots in {out}")
    missed = [i for i in idents if i not in shown]
    if missed:
        print("not shown:", " ".join(missed))
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
