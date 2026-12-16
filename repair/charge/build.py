"""Generate a small replacement slice on the firmware build VM."""
import hashlib
import struct
import subprocess
from pathlib import Path

base = Path('repair/charge')
source = Path('work/m1/system/priv-app/KeyguardSmartisan/oat/arm64/KeyguardSmartisan.odex')
data = bytearray(source.read_bytes())
data[4986480:4986484] = bytes.fromhex('1f2003d5')  # previously verified slide fix
assert hashlib.sha256(data).hexdigest() == '709425f079ac2822af41704578c0889a1c205f76f4cf46734e7f973df07fc691'
subprocess.run(['aarch64-linux-gnu-as', 'charge.s', '-o', 'charge.o'], cwd=base, check=True)
subprocess.run(['aarch64-linux-gnu-objcopy', '-O', 'binary', '-j', '.text',
                'charge.o', 'raw.bin'], cwd=base, check=True)
patch = (base/'raw.bin').read_bytes()
pos = 4096 + 0x466be4
assert len(patch) == 0xa8
for start, end, expected in [(0,4,0xaa1303e1),(0x30,0x34,0xaa0303f5),(0x50,0x8c,0xb9006e75)]:
    assert struct.unpack_from('<I',data,pos+start)[0] == expected
    data[pos+start:pos+end] = patch[start:end]
chunk = data[pos:pos+0x8c]
(base/'charge.bin').write_bytes(chunk)
print(pos, len(chunk), len(data)-pos-len(chunk), hashlib.sha256(data).hexdigest())
print(chunk.hex())

# adjustStepAnimation: only when real level is 100 and image isn't full,
# use the stock updateBatteryBaseImage(100) + quitBatteryStepAnimation path.
site = 0x4666a4
assert struct.unpack_from('<I', data, 4096+site)[0] == 0x14000014
struct.pack_into('<I', data, 4096+site, 0x14000000 | ((0x466710-site)//4))
(base/'finish.odex').write_bytes(data)
print('finish',4096+site,len(data)-4096-site-4,hashlib.sha256(data).hexdigest())
