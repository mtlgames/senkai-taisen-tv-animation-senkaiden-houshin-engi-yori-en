import struct
import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "debug"))
import save  # noqa: E402
import view  # noqa: E402


def card():
    buf = bytearray(16 * save.BLOCK)
    buf[save.FRAME] = 0x51
    buf[save.FRAME + 10:save.FRAME + 30] = (save.NAME + b"1").ljust(20, b"\0")
    data = bytearray(save.SIZE)
    struct.pack_into("<I", data, 4, 7)
    struct.pack_into("<I", data, 0, save.checksum(data))
    buf[save.BLOCK + save.DATA:save.BLOCK + save.DATA + save.SIZE] = data
    return bytes(buf)


class Debug(unittest.TestCase):
    def test_save_edit_keeps_the_checksum_valid(self):
        out = save.edit(card(), 1, [(2, 99)], [(0x1000, 5)])
        at = save.find(out, 1)
        data = out[at:at + save.SIZE]
        self.assertEqual(struct.unpack_from("<III", data, 0)[0], save.checksum(data))
        self.assertEqual(struct.unpack_from("<I", data, 8)[0], 99)
        self.assertEqual(struct.unpack_from("<I", data, 0x1000)[0], 5)

    def test_text_ops_are_the_inline_ones(self):
        inline = b"\x0f\x05\x00\x01\x00" + struct.pack("<H", 4 + 3) + b"ab\x1b\x00"
        call = b"\x0f\x05\x00\x01\x00\x34\x12"
        self.assertEqual(view.text_ops(b"\x40\x00\x00\x00" + inline + call), [4])


if __name__ == "__main__":
    unittest.main()
