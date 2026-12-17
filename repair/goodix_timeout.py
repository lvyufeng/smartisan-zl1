"""Build a temporary ZL1 RC3 boot trial. Verify screen-off unlock before adoption."""
import gzip
import hashlib
from pathlib import Path
import struct
import sys
import zlib

SOURCE = "88a86c1f3a59c3d7cd20e42c204b9a18411c3d10e6c493b7cae5568bcd3564d9"
IMAGE = "f2f1e61d585733b2d39ff9462a482da0af09be207d984b76318d958d9f745357"
PAGE = 4096


def align(size):
    return (size + PAGE - 1) // PAGE * PAGE


def build(boot):
    if hashlib.sha256(boot).hexdigest() != SOURCE:
        raise ValueError("expected original RC3 test boot")
    header = bytearray(boot[:PAGE])
    size, _, length = struct.unpack_from("<III", header, 8)
    start = PAGE + align(size)
    ramdisk = boot[start:start + length]
    stream = zlib.decompressobj(31)
    image = bytearray(stream.decompress(boot[PAGE:PAGE + size]))
    if not stream.eof or hashlib.sha256(image).hexdigest() != IMAGE:
        raise ValueError("unexpected kernel")
    # gf_irq passes 1000 ticks to jiffies_to_msecs (10 ms/tick).
    # Limit only the timed hold. Keep IRQ, notification and early release intact.
    offset = 0x7c0c94
    if struct.unpack_from("<I", image, offset)[0] != 0xd2807d00:
        raise ValueError("unexpected gf_irq instruction")
    struct.pack_into("<I", image, offset, 0xd2800000 | (300 << 5))
    kernel = gzip.compress(bytes(image), mtime=0) + stream.unused_data
    struct.pack_into("<I", header, 8, len(kernel))
    digest = hashlib.sha1()
    for part in (kernel, ramdisk, b""):
        digest.update(part)
        digest.update(struct.pack("<I", len(part)))
    header[576:596] = digest.digest()
    return header + kernel + bytes(align(len(kernel)) - len(kernel)) + boot[start:]


if __name__ == "__main__":
    source, target = sys.argv[1:]
    candidate = build(Path(source).read_bytes())
    with open(target, "xb") as output:
        output.write(candidate)
