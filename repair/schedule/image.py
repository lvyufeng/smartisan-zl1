"""Restore M1's dex2oat task-list mode for the LeEco CPU controller."""
from pathlib import Path
import gzip
import hashlib
import struct
from port.stage import ramdisk

src = Path('usb60.img').read_bytes()
assert hashlib.sha256(src).hexdigest() == '6e9364fd556a1be29c69c05b8caa3b5640ee2a30515ef49197403783384efa35'
k, _, n = struct.unpack_from('<III', src, 8)
offset = 4096 + ((k+4095)//4096)*4096
raw = gzip.decompress(src[offset:offset+n])
before = b'    chmod 0664 /dev/cpuctl/dex2oat/tasks\n'
after = before.replace(b'0664', b'0666')
expected = ramdisk(src)
assert raw.count(before) == expected['init.rc'].count(before) == 1
expected['init.rc'] = expected['init.rc'].replace(before, after)
rd = gzip.compress(raw.replace(before, after), compresslevel=6, mtime=0)
out = bytearray(src[:offset] + rd + bytes(-len(rd) % 4096))
struct.pack_into('<I', out, 16, len(rd))
h = hashlib.sha1()
for blob in (src[4096:4096+k], rd, b''):
    h.update(blob)
    h.update(struct.pack('<I', len(blob)))
out[576:596] = h.digest()
assert ramdisk(out) == expected and len(out) < 67108864
Path('dex60.img').write_bytes(out)
print(len(out), hashlib.sha256(out).hexdigest())
