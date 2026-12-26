"""Disassembler for the script bytecode (docs/re/text.md). Offsets are from the script base (file offset 4 of a
chunk); every code and text pointer in an operand is relative to it.

decode() gives one instruction's length and the offsets it points to, walk() follows control flow from one entry,
disasm() walks from the entry and then sweeps the rest, so every byte is an instruction, a text character or a table.
"""

# Opcode -> number of arguments its handler reads through the argument reader 0x80035EEC: a u16 mask (2 bits per
# argument: u8, u16, 4 bytes, variable number), then the arguments. 0 = nothing read. From the handlers in the table
# at 0x800C4E30; 2D and 2E are the debug forms of 30 and 31.
ARGS = {
    0x00: 0, 0x01: 0, 0x02: 1, 0x03: 1, 0x04: 0, 0x05: 1, 0x06: 2, 0x07: 1, 0x08: 3, 0x09: 1, 0x0A: 2, 0x0D: 0,
    0x0E: 2, 0x0F: 2, 0x10: 0, 0x11: 2, 0x12: 1, 0x13: 1, 0x14: 1, 0x15: 1, 0x16: 1, 0x17: 1, 0x18: 1, 0x19: 0,
    0x1A: 1, 0x1B: 0, 0x1C: 3, 0x1D: 0, 0x1E: 0, 0x1F: 0, 0x20: 1, 0x21: 0, 0x22: 1, 0x23: 1, 0x24: 0, 0x25: 6,
    0x26: 4, 0x27: 3, 0x28: 1, 0x29: 0, 0x2A: 1, 0x2B: 1, 0x2C: 2, 0x2D: 6, 0x2E: 8, 0x2F: 1, 0x30: 6, 0x31: 8,
    0x32: 0, 0x33: 0, 0x3B: 2, 0x3C: 2, 0x3D: 0, 0x3E: 0, 0x3F: 1, 0x40: 2, 0x41: 0, 0x42: 2, 0x43: 2, 0x44: 1,
    0x45: 0, 0x46: 0, 0x47: 4, 0x48: 4, 0x49: 2, 0x4A: 2, 0x4B: 1, 0x4C: 1, 0x4D: 1, 0x4E: 1, 0x4F: 1, 0x50: 1,
    0x51: 2, 0x52: 2, 0x53: 2, 0x54: 2, 0x55: 4, 0x56: 1, 0x57: 1, 0x58: 2, 0x59: 4, 0x5A: 3, 0x5B: 4, 0x5C: 3,
    0x5D: 4, 0x5E: 3, 0x5F: 3, 0x60: 2, 0x61: 2, 0x62: 2, 0x65: 1, 0x66: 3, 0x67: 1, 0x68: 2, 0x69: 2, 0x6A: 5,
    0x6B: 1, 0x6C: 2, 0x6D: 1, 0x6E: 2, 0x6F: 1, 0x70: 0, 0x71: 0, 0x72: 0, 0x73: 0, 0x74: 0, 0x75: 2, 0x76: 3,
    0x79: 3, 0x7B: 2, 0x7C: 3, 0x7D: 0, 0x7E: 0, 0x7F: 0, 0x82: 3, 0x83: 0, 0x84: 4, 0x85: 3, 0x86: 3, 0x87: 1,
    0x88: 2, 0x89: 5, 0x8A: 1, 0x8B: 1, 0x8C: 3, 0x8D: 2, 0x8E: 2, 0x8F: 2, 0x90: 2, 0x91: 0, 0x92: 4, 0x93: 2,
    0x94: 2, 0x95: 1, 0x96: 1, 0x97: 3, 0x98: 2, 0x99: 0, 0x9A: 2, 0x9B: 2, 0x9C: 2, 0x9D: 1, 0x9E: 1, 0x9F: 1,
    0xA0: 1, 0xA1: 5, 0xA2: 2, 0xA3: 1, 0xA4: 1, 0xA5: 4, 0xA6: 1, 0xA7: 1, 0xA8: 1, 0xA9: 1, 0xAA: 2, 0xAB: 2,
    0xAC: 2, 0xAD: 2, 0xAE: 1, 0xAF: 1, 0xB0: 3, 0xB1: 0, 0xB2: 0, 0xB3: 1, 0xB4: 1, 0xB5: 2, 0xB6: 4, 0xB7: 2,
    0xB8: 5,
}
CHOICES = (0x2D, 0x2E, 0x2F, 0x30, 0x31)  # argument 0 entries follow the arguments
CHOICE_SIZE = {0x00: 4, 0x40: 10, 0x80: 10, 0xC0: 12}  # bytes after an entry's flag byte
ENDS = {0x00}  # ends a text run (and returns from a called one)
NO_FALL = {0x1E, 0x22, 0x23, 0x24, 0x29, 0x2A, 0x32, 0x69}  # control never reaches the next byte
TEXT_OPS = {0x00, 0x01, 0x02, 0x03, 0x04, 0x06, 0x07, 0x0A, 0x0D}  # the escapes real dialogue uses
# a 41-byte table of numbers that 388 chunks carry (opcode 7C reads it), between or after their code
TABLE = bytes.fromhex("15161718191b1c1d1e1f20212224252627292a2b2c2d2e2f303133000102030405060708090b0c0e00")


class Bad(Exception):
    pass


def u16(b, p):
    return b[p] | b[p + 1] << 8


def char_size(c):
    """The game's text reader: ASCII and half-width kana are one byte, anything else starts a pair."""
    return 1 if c < 0x80 or 0xA0 <= c <= 0xDF else 2


def decode(b, p, op):
    """p is just after the opcode byte. Returns (next, [(offset, "code"|"text")], falls_through, args)."""
    if op not in ARGS:
        raise Bad(f"unknown opcode {op:02X} at {p - 1:X}")
    args = []
    targets = []
    if ARGS[op]:
        mask = u16(b, p)
        p += 2
        for i in range(ARGS[op]):
            kind = (mask >> (2 * i)) & 3
            args.append((kind, b[p] if kind == 0 else u16(b, p)))
            p += (1, 2, 4, 2)[kind]
    if op in CHOICES or op == 0x97:
        for _ in range(args[0][1]):
            flag = b[p] & 0xC0
            if not flag:  # text offset, then where picking it goes
                targets += [(u16(b, p + 1), "text"), (u16(b, p + 3), "code")]
            p += 1 + (CHOICE_SIZE[flag] if op != 0x97 else (0 if flag else 4))
    elif op == 0x2C:  # wait for a button: (button, target) entries
        for _ in range(args[0][1]):
            targets.append((u16(b, p + 1), "code"))
            p += 3
    elif op in (0x22, 0x23):  # (value, target) pairs up to a target of FFFF
        while True:
            target = u16(b, p + 2)
            p += 4
            if target == 0xFFFF:
                break
            targets.append((target, "code"))
    elif op == 0x24:  # (weight, target) entries; the weights of a full table add up to 100
        total = 0
        while total < 100:
            weight, target = b[p], u16(b, p + 1)
            p += 3
            if target == 0xFFFF:
                break
            targets.append((target, "code"))
            total += weight
    elif op == 0x1C:  # if: where "else" starts and where the block ends
        targets += [(args[1][1], "code"), (args[2][1], "code")]
    elif op in (0x28, 0x2A):
        targets.append((args[0][1], "code"))
    elif op == 0x75:
        targets.append((args[1][1], "code"))
    elif op in (0x0E, 0x0F):  # show the text at argument 1: read in place when it follows, else called
        targets.append((args[1][1], "text"))
    if p > len(b):
        raise Bad(f"opcode {op:02X} runs past the end")
    return p, targets, op not in NO_FALL, args


def walk(b, seen, entry, mode="code"):
    """Add every instruction reachable from entry to seen {(offset, mode): (end, "op"|"char"|"data", op, args)}."""
    work = [(entry, mode)]
    while work:
        p, mode = work.pop()
        while (p, mode) not in seen and not (mode == "code" and p == len(b)):
            if p >= len(b):
                raise Bad(f"ran off the end at {p:X}")
            start = p
            if mode == "text" and b[p] != 0x1B:
                p += char_size(b[p])
                if p > len(b):
                    raise Bad("half a character at the end")
                seen[start, mode] = (p, "char", None, None)
                continue
            if mode == "text":
                p += 1
            op = b[p]
            p, targets, falls, args = decode(b, p + 1, op)
            seen[start, mode] = (p, "op", op, args)
            inline = False
            for target, kind in targets:
                if mode == "code" and op in (0x0E, 0x0F) and target == p:
                    inline = True
                else:
                    work.append((target, "text" if mode == "text" else kind))
            if inline:  # the text follows the instruction, and code resumes after its 1B 00
                p = _inline(b, seen, p, work)
            elif mode == "text" and op in ENDS:
                break
            elif not falls:
                break


def _inline(b, seen, p, work):
    while True:
        if p >= len(b):
            raise Bad(f"text runs off the end at {p:X}")
        start = p
        if b[p] != 0x1B:
            p += char_size(b[p])
            seen[start, "text"] = (p, "char", None, None)
            continue
        op = b[p + 1]
        p, targets, falls, args = decode(b, p + 2, op)
        seen[start, "text"] = (p, "op", op, args)
        work += [(target, "text") for target, _ in targets]
        if op in ENDS or not falls:
            return p


def covered(b, seen):
    mark = bytearray(len(b))
    for (start, _), item in seen.items():
        mark[start:item[0]] = b"\x01" * (item[0] - start)
    return mark


def looks_like_text(b, p):
    """Two Shift-JIS punctuation, kana or kanji pairs in a row."""
    def pair(q):
        return q + 1 < len(b) and b[q + 1] >= 0x40 and (b[q] in (0x81, 0x82, 0x83) or 0x88 <= b[q] <= 0x9F)
    return pair(p) and pair(p + 2)


def disasm(b):
    """(seen, errors): everything walked from the entry, then each unreached region taken in order as text or code.
    errors maps the offsets that decode as neither (the data tables of SCP/MAIN) to the reason."""
    seen = {}
    errors = {}
    start = b.find(TABLE)
    while start >= 0:
        seen[start, "data"] = (start + len(TABLE), "data", None, None)
        start = b.find(TABLE, start + 1)
    try:
        walk(b, seen, 0)
    except (Bad, IndexError, KeyError) as e:
        errors[-1] = str(e)
    mark = covered(b, seen)
    p = mark.find(0)
    while p >= 0:
        trial = dict(seen)
        try:
            walk(b, trial, p, "text" if looks_like_text(b, p) else "code")
        except (Bad, IndexError, KeyError) as e:
            errors[p] = str(e)
        else:
            seen = trial
            mark = covered(b, seen)
        p = mark.find(0, p + 1)
    return seen, errors
