"""Disassemble the whole program once, so grep answers "who touches this gp variable or address".

    python -X utf8 tools/debug/exedis.py            writes work/dis/exe.txt
    python -X utf8 tools/debug/exedis.py gp e3c     instructions that read or write 0xE3C(gp), with their function
    python -X utf8 tools/debug/exedis.py f 80034FC4 one function (from its address to the jr $ra that ends it)

Lines are "address  instruction"; a lui + addiu/load/store pair is followed by its full address.
"""
import re
import struct
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parents[2]
EXE = ROOT / "work" / "tree" / "SLPS_027.36"
OUT = ROOT / "work" / "dis" / "exe.txt"
BASE = 0x8000F800
CODE = (0x80018200, 0x800AE000)


def dump():
    exe = EXE.read_bytes()
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    lines, high = [], {}
    for a in range(*CODE, 4):
        raw = exe[a - BASE:a - BASE + 4]
        ins = next(md.disasm(raw, a), None)
        text = f"{ins.mnemonic} {ins.op_str}" if ins else ".word " + raw[::-1].hex()
        w = struct.unpack("<I", raw)[0]
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        low = imm - 0x10000 if imm & 0x8000 else imm
        if op == 0x0F:
            high[rt] = (imm << 16, a)
        elif op in (0x09, 0x0D) or 0x20 <= op <= 0x2B:
            if rs in high and a - high[rs][1] <= 0x40:
                text += f"   ; {(high[rs][0] + (imm if op == 0x0D else low)) & 0xFFFFFFFF:08X}"
            elif rs == 28:
                text += f"   ; gp {imm:x}"
            if op in (0x09, 0x0D, 0x23, 0x24, 0x25, 0x20, 0x21):
                high.pop(rt, None)
        lines.append(f"{a:08X}  {text}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="ascii")
    return lines


def load():
    return OUT.read_text(encoding="ascii").splitlines() if OUT.is_file() else dump()


def functions(lines):
    """Start index of the function each line is in: the line after the previous jr $ra and its delay slot."""
    start, out = 0, []
    for i, line in enumerate(lines):
        if i >= 2 and lines[i - 2].endswith("jr $ra"):
            start = i
        out.append(start)
    return out


def main(argv):
    lines = load()
    if argv[:1] == ["gp"]:
        starts = functions(lines)
        want = re.compile(rf"; gp {argv[1].lower()}$")
        for i, line in enumerate(lines):
            if want.search(line):
                print(f"{lines[starts[i]][:8]}: {line}")
    elif argv[:1] == ["f"]:
        i = (int(argv[1], 16) - CODE[0]) // 4
        end = next(j for j in range(i, len(lines)) if lines[j].endswith("jr $ra")) + 2
        print("\n".join(lines[i:end]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
