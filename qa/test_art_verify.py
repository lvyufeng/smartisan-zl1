import hashlib
import io
import struct
import unittest
import zlib

from repair.audio.art_verify import ValidationError, _parse_boot_list, _validate_dex_stream


class ArtInputs(unittest.TestCase):
    def test_boot_order(self):
        names = ["/system/framework/framework.jar", "/system/framework/framework.jar:classes2.dex"]
        names += [f"/system/framework/lib{i}.jar" for i in range(21)]
        self.assertEqual(len(_parse_boot_list("\n".join(names))), 22)
        for other in (names[1:], names[::-1], names[:-1] + names[-2:-1],
                      names[:-1] + ["/system/framework/../bad.jar"]):
            with self.assertRaises(ValidationError):
                _parse_boot_list("\n".join(other))

    def test_header_integrity(self):
        # Header fixture only. The verifier checks integrity, not ART semantics.
        buf = bytearray(112)
        buf[:8] = b"dex\n035\0"
        struct.pack_into("<I", buf, 32, len(buf))
        buf[12:32] = hashlib.sha1(buf[32:]).digest()
        struct.pack_into("<I", buf, 8, zlib.adler32(buf[12:]))
        self.assertEqual(_validate_dex_stream(io.BytesIO(buf), "fixture").classes, 0)
        for offset in (0, 8, 12, 32, 96):
            invalid = buf.copy()
            invalid[offset] ^= 1
            with self.assertRaises(ValidationError):
                _validate_dex_stream(io.BytesIO(invalid), "invalid")
