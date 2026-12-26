"""Rebuild a script body with texts of other lengths: every offset stored in an instruction is moved along.

    new = reloc.rebuild(body, {old text offset: new bytes with the final 1B 00})

Works on bodies vm.disasm decodes whole (all 404 scenario chunks, SCP/MAIN S01 S08 S09 S13). pointers() lists the
operands that hold an offset from the script base; docs/re/text.md says how that list was proven.
"""
import textfmt
import vm

TABLE_VAR = 0x39  # opcode 76 stores the number table's offset (or a point inside it) in this variable for opcode 7C


class Unknown(Exception):
    """The script uses something whose offsets are not mapped."""


def pointers(b, start, mode):
    """[(position of the u16, its value)] of the instruction at start."""
    p = start + (2 if mode == "text" else 1)
    op = b[p - 1]
    out, args = [], []
    if vm.ARGS[op]:
        mask = vm.u16(b, p)
        p += 2
        for i in range(vm.ARGS[op]):
            kind = mask >> 2 * i & 3
            args.append((kind, p))
            p += (1, 2, 4, 2)[kind]

    def arg(i):
        kind, at = args[i]
        if kind != 1:
            raise Unknown(f"opcode {op:02X} at {start:X}: argument {i} is not a u16 offset")
        out.append((at, vm.u16(b, at)))

    def value(i):
        kind, at = args[i]
        return b[at] if kind == 0 else vm.u16(b, at) if kind != 2 else int.from_bytes(b[at:at + 4], "little")

    if op in (0x0E, 0x0F, 0x75):
        arg(1)
    elif op in (0x28, 0x2A):
        arg(0)
    elif op == 0x1C:
        for i in range(3):
            arg(i)
    elif op == 0x76 and args[0][0] == 1 and value(0) == TABLE_VAR and args[2][0] == 1:
        arg(2)
    elif op in vm.CHOICES or op == 0x97:
        for _ in range(value(0)):
            flag = b[p] & 0xC0
            if not flag:
                out += [(p + 1, vm.u16(b, p + 1)), (p + 3, vm.u16(b, p + 3))]
            p += 1 + (vm.CHOICE_SIZE[flag] if op != 0x97 else (0 if flag else 4))
    elif op == 0x2C:
        for _ in range(value(0)):
            out.append((p + 1, vm.u16(b, p + 1)))
            p += 3
    elif op in (0x22, 0x23):
        while vm.u16(b, p + 2) != 0xFFFF:
            out.append((p + 2, vm.u16(b, p + 2)))
            p += 4
    elif op == 0x24:
        total = 0
        while total < 100 and vm.u16(b, p + 1) != 0xFFFF:
            total += b[p]
            out.append((p + 1, vm.u16(b, p + 1)))
            p += 3
    elif op == 0x6A and (value(0), value(1)) in ((1, 0), (26, 0)) or op == 0x6A and value(0) == 28:
        raise Unknown(f"opcode 6A {value(0)} at {start:X} takes offsets of data")
    elif op in (0x43, 0xB0, 0xB5, 0xB6, 0xB8):
        raise Unknown(f"opcode {op:02X} at {start:X} takes offsets of data")
    return out


def rebuild(b, texts):
    if not texts:
        return bytes(b)
    seen, errors = vm.disasm(b)
    if errors:
        raise Unknown("the script does not decode whole")
    spans = {start: end for start, end, _ in textfmt.runs(b, seen)}
    for start in texts:
        if start not in spans:
            raise Unknown(f"no text starts at {start:X}")
    for (start, mode), item in seen.items():  # a code inside a text is written back as a token, offset and all
        if mode == "text" and item[1] == "op" and pointers(b, start, mode) and any(
                s <= start < spans[s] for s in texts):
            raise Unknown(f"the text around {start:X} holds an offset")
    items = sorted((start, item[0]) for (start, _), item in seen.items())
    new, moved, at = bytearray(), {}, 0  # moved: old offset -> new offset, for every byte that is kept
    for start, end in items:
        if start < at:  # inside a replaced text
            continue
        if start != at:
            raise Unknown(f"bytes at {at:X} are not decoded")
        moved[start] = len(new)
        if start in texts:
            new += texts[start]
            at = spans[start]
        else:
            for i in range(start, end):
                moved[i] = len(new) + i - start
            new += b[start:end]
            at = end
    moved[len(b)] = len(new)
    for (start, mode), (end, kind, _, _) in seen.items():
        if kind != "op" or start not in moved:
            continue
        for position, target in pointers(b, start, mode):
            if target not in moved:
                raise Unknown(f"the instruction at {start:X} points inside a replaced text ({target:X})")
            new[moved[position]:moved[position] + 2] = moved[target].to_bytes(2, "little")
    return bytes(new)
