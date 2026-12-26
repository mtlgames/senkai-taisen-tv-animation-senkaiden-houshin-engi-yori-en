"""Name entry (asm/nameentry.asm, insert.name_entry): the built name converter on a CPU emulator, and the lists the
screen compares with. Needs a build."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import insert  # noqa: E402
import textfmt  # noqa: E402

EXE, S12 = ROOT / "work/en/SLPS_027.36", ROOT / "work/en/SCP/MAIN/S12.BIN"
NAME_COPY = struct.pack("<II", 0x90A80000, 0x90A90001)  # lbu t0, 0(a1); lbu t1, 1(a1)


@unittest.skipUnless(EXE.is_file() and S12.is_file(), "no build")
class Entry(unittest.TestCase):
    def test_accepted_name_is_stored_one_byte_a_letter(self):
        import unicorn
        from unicorn.mips_const import UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_RA
        exe = EXE.read_bytes()
        at = exe.index(NAME_COPY)
        while exe[at + 10:at + 12] != b"\x00\x11":  # then beqz t0
            at = exe.index(NAME_COPY, at + 4)
        entry = textfmt.EXE_BASE + at
        cpu = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
        cpu.mem_map(0, 0x200000)
        cpu.mem_write(textfmt.EXE_BASE + 0x800 - 0x80000000, exe[0x800:])
        for typed, stored in (("Sosho", b"Sosho"), ("AZaz09", b"AZaz09"), ("", b"")):
            cpu.mem_write(0x1F0000, insert.fullwidth(typed) + b"\0\0")
            for register, value in ((UC_MIPS_REG_A0, 0x801F0100), (UC_MIPS_REG_A1, 0x801F0000),
                                    (UC_MIPS_REG_RA, 0x801F8000)):
                cpu.reg_write(register, value)
            cpu.emu_start(entry, 0x801F8000, count=1000)
            self.assertEqual(bytes(cpu.mem_read(0x1F0100, len(stored) + 1)), stored + b"\0")

    def test_passwords_are_typeable(self):
        exe = EXE.read_bytes()
        table = 0x800AD564 - textfmt.EXE_BASE
        pointers = struct.unpack_from("<5I", exe, table)
        words = [exe[p - textfmt.EXE_BASE:exe.index(b"\0", p - textfmt.EXE_BASE)] for p in pointers]
        self.assertEqual(sorted(words), sorted(insert.fullwidth(w) for w in
                                               ("Staff", "Amity", "Lotus", "Crest", "Meteor")))

    def test_the_screen_keeps_its_mode(self):
        """0x80032168 stores what the caller asked for (0 name, else password). A test patch there once forced names."""
        at = 0x80032168 - textfmt.EXE_BASE
        self.assertEqual(EXE.read_bytes()[at:at + 4], (textfmt.TREE / textfmt.EXE).read_bytes()[at:at + 4])

    def test_the_third_page_has_no_kanji(self):
        """In both modes (S12 keeps a table of pages for each): the password's page still listed kanji in phase 7."""
        body = S12.read_bytes()[4:]
        for table in (126, 308):
            _, _, start, label, end = struct.unpack_from("<5H", body, table)
            for page in (body[start:end], body[label:label + 8]):
                self.assertRegex(page.decode("cp932"), "^[\uff01-\uff5e\u3000]+$")

    def test_reserved_names(self):
        body = S12.read_bytes()[4:]
        taken = body[insert.NAMES_AT:body.index(b"\0\0\0\0", insert.NAMES_AT)].split(b"\0\0")
        self.assertEqual(taken, [insert.fullwidth(n) for n in insert.NAMES_TAKEN])


if __name__ == "__main__":
    unittest.main()
