"""Who says each line and which branch it is on, read from the script bytecode, for the story pass.

    python -X utf8 tools/flow.py            writes script/flow.tsv (needs work/tree; about 10 s)
    python -X utf8 tools/flow.py check      exits 1 when script/flow.tsv is not what the bytecode says

script/flow.tsv, one line per text: id, speaker, path, next
    speaker   the Japanese name plate on screen with the line. `?X`: no plate is drawn for this line, X was the last one
              (the hero without a plate, or a system message). `X/Y`: the plate depends on the way here.
    path      the branches the line lies behind, outermost first, joined with ` > `; empty on the path every visit takes.
              `if 12c:0:14` = the test (variable:comparison:value) holds, `else ..` = it fails, `case v` = a value of a switch,
              `random n`, `pick ID` = after the choice whose text is entry ID. Two different paths of one branch point (the
              part after @) are never seen in one visit of the scene, unless it loops.
    next      for a choice: the first line shown after picking it
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import scripts
import textfmt
import vm

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "script/flow.tsv"
END_IF = 0x1D
TESTS = (0x25, 0x26, 0x27, 0x79)


def edges(b, seen, texts):
    """{offset: [(next offset, label or None)]} over the code, and {offset: text offset} of the texts it shows."""
    out, shows, calls = {}, {}, []
    for (p, mode), (end, kind, op, args) in seen.items():
        if mode != "code" or kind != "op" or op in TESTS or op == END_IF:  # tests: read with their `if`
            continue
        out[p] = go = []
        if op in (0x0E, 0x0F):
            at = args[1][1]
            shows[p] = at
            go.append((texts[at][0] if at == end and at in texts else end, None))
        elif op == 0x1C:
            tests, q = [], end
            while (q, "code") in seen and seen[q, "code"][2] in TESTS:
                stop, _, _, a = seen[q, "code"]
                tests.append(":".join(f"{v:x}" for _, v in a))
                q = stop
            name = " and ".join(tests) + f"@{p:04x}"
            go += [(args[0][1], f"if {name}"), (args[1][1], f"else {name}")]
        elif op in vm.CHOICES or op == 0x97:
            pairs = vm.decode(b, p + 1, op)[1]
            for (text, _), (target, _) in zip(pairs[::2], pairs[1::2]):
                go.append((target, f"pick {text:04x}@{p:04x}"))
            go.append((end, None))
        elif op in (0x22, 0x23):
            q = p + 3 + sum((1, 2, 4, 2)[k] for k, _ in args)  # vm.decode leaves the values of the pairs out
            while vm.u16(b, q + 2) != 0xFFFF:
                go.append((vm.u16(b, q + 2), f"case {vm.u16(b, q):x}@{p:04x}"))
                q += 4
        elif op == 0x24:
            go += [(t, f"random {n}@{p:04x}") for n, (t, _) in enumerate(vm.decode(b, p + 1, op)[1])]
        elif op == 0x28:
            calls.append((args[0][1], end))
            go.append((end, None))
        else:
            go += [(t, None) for t, what in vm.decode(b, p + 1, op)[1] if what == "code"]
            if op not in vm.NO_FALL:
                go.append((end, None))
    return out, shows, calls


def order(graph, roots):
    """Reverse postorder from the roots."""
    done, out = set(), []
    for root in roots:
        stack = [(root, iter(graph.get(root, ())))]
        if root in done:
            continue
        done.add(root)
        while stack:
            node, it = stack[-1]
            for nxt in it:
                if nxt not in done:
                    done.add(nxt)
                    stack.append((nxt, iter(graph.get(nxt, ()))))
                    break
            else:
                out.append(node)
                stack.pop()
    return out[::-1]


def dominators(graph, root):
    """{node: immediate dominator} (Cooper, Harvey, Kennedy)."""
    rpo = order(graph, [root])
    rank = {n: i for i, n in enumerate(rpo)}
    before = {}
    for n in rpo:
        for m in graph.get(n, ()):
            before.setdefault(m, []).append(n)
    idom = {root: root}
    changed = True
    while changed:
        changed = False
        for n in rpo[1:]:
            best = None
            for m in before[n]:
                if m in idom:
                    if best is None:
                        best = m
                    else:
                        a, c = m, best
                        while a != c:
                            while rank[a] > rank[c]:
                                a = idom[a]
                            while rank[c] > rank[a]:
                                c = idom[c]
                        best = a
            if idom.get(n) != best:
                idom[n] = best
                changed = True
    return idom


def chunk(b, ident, main=False):
    """[(id, speaker, path, next)] for one script body."""
    seen = vm.disasm(b)[0]
    spans = textfmt.script_entries(b, ident, main=main, seen=seen)
    entries = {s: e for s, _, e in spans}
    texts = {items[0][0]: (end, items) for _, end, items in textfmt.runs(b, seen)}
    flow, shows, calls = edges(b, seen, texts)

    # a node per labelled edge, so a branch dominates exactly the lines behind it. A subroutine hangs off its callers.
    graph, names = {"root": []}, {}
    for p, go in flow.items():
        graph[p] = []
        for n, (t, label) in enumerate(go):
            if label:
                names[p, n] = label
                graph[p].append((p, n))
                graph[p, n] = [t]
            else:
                graph[p].append(t)
    for target, _ in calls:
        graph["root"].append(target)
    graph["root"].insert(0, 0)
    reached = set(order(graph, ["root"]))
    for p in sorted(flow):  # code only another scene's script enters
        if p not in reached:
            graph["root"].append(p)
            reached |= set(order(graph, [p]))
    idom = dominators(graph, "root")

    def path(node):
        out = []
        while node != "root":
            if node in names:
                out.append(names[node])
            node = idom[node]
        return out[::-1]

    # the plate at each instruction: {(name, drawn since the last line)}
    states, work = {}, [(p, ("", False)) for p in graph["root"]]
    while work:
        p, state = work.pop()
        if state in states.setdefault(p, set()):
            continue
        states[p].add(state)
        if p in shows and shows[p] in entries:
            entry = entries[shows[p]]
            if entry["box"] == "name":
                state = (textfmt.TOKEN.sub("", entry["jp"]), True)
            elif entry["box"] == "say":
                state = (state[0], False)
        work += [(t, state) for t in graph.get(p, ())]

    first = {}

    def shown_after(p):
        """The first line a player sees from p on."""
        if p not in first:
            queue, been, first[p] = [p], set(), ""
            for q in queue:
                if q in been:
                    continue
                been.add(q)
                if q in shows and entries.get(shows[q], {}).get("box") not in (None, "name"):
                    first[p] = entries[shows[q]]["id"]
                    break
                queue += graph.get(q, ())
        return first[p]

    rows = {}
    for p, at in shows.items():
        if at not in entries or entries[at]["box"] == "name":
            continue
        plates = states.get(p, {("", False)})
        speaker = "/".join(sorted({("" if fresh else "?") + name for name, fresh in plates if name}))
        rows.setdefault(at, (speaker if entries[at]["box"] == "say" else "", path(p), ""))
    for node, label in names.items():
        if label.startswith("pick "):
            at = int(label[5:9], 16)
            if at in entries:
                rows.setdefault(at, ("", path(node[0]), shown_after(graph[node][0])))

    def full(label):
        return label.replace("pick ", f"pick {ident}.")

    return [(entries[at]["id"], who, " > ".join(map(full, way)), nxt) for at, (who, way, nxt) in sorted(rows.items())]


def one(job):
    return chunk(*job)


def build(tree=textfmt.TREE):
    jobs = [(d[4:], f"{f.stem}.{i:02x}") for f in scripts.files(tree) for i, _, d, _ in scripts.chunks(f)]
    quiz = (Path(tree) / "SCP/MAIN/S08.BIN").read_bytes()
    jobs.append((quiz[4:4 + int.from_bytes(quiz[2:4], "big")], "S08", True))
    with ProcessPoolExecutor(8) as pool:
        rows = [r for part in pool.map(one, jobs, chunksize=8) for r in part]
    return "id\tspeaker\tpath\tnext\n" + "".join("\t".join(r) + "\n" for r in rows)


def load():
    """{id: (speaker, path, next)}"""
    lines = OUT.read_text(encoding="utf-8").split("\n")[1:-1]
    return {i: tuple(rest) for i, *rest in (line.split("\t") for line in lines)}


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["check"]):
        sys.exit(__doc__)
    text = build()
    if sys.argv[1:]:
        sys.exit(0 if OUT.read_text(encoding="utf-8") == text else "script/flow.tsv is stale: run tools/flow.py")
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"{text.count(chr(10)) - 1} lines in {OUT}")
