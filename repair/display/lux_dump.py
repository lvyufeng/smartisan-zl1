"""Smartisan 6.1.3 M1 ARM64: make AutoBrightnessController.dump observational.

This is specific to the precompiled services.odex. The normal sensor handler
checks isEmpty before updating; dump called the mutating stabilizer without
that test. Report the last stabilized sample only when it has a timestamp.
"""
from pathlib import Path
from hashlib import sha256
import struct

BASE = '64c38e79fb2e8df19391404476406ec8f5541f8e54a19041329a2296311be19d'
START = 0x1000 + 0x12a5858
END = 0x1000 + 0x12a587c
SKIP = 0x1000 + 0x12a59f4

def patch(original):
    if sha256(original).hexdigest() != BASE:
        raise ValueError("Unexpected services.odex; only the M1 6.1.3 ARM64 build is supported")
    # At entry x1 holds mLuxesStabilizer. Reuse the existing no-spline path
    # when it is absent or the sample window has been reset. Zero lux is valid.
    words = (
        0x34000001 | (((SKIP - START)//4)<<5),       # cbz w1, skip
        0xb9401820,                                   # ldr w0, [x1, #24] (time)
        0x34000000 | (((SKIP - START - 8)//4)<<5),   # cbz w0, skip
        0xb9401420,                                   # ldr w0, [x1, #20] (lux)
        0x14000000 | ((END - START - 16)//4),        # b convert_to_float
    )
    data = struct.pack('<5I',*words) + struct.pack('<I',0xd503201f)*4
    if len(data)!=END-START:
        raise ValueError("Unexpected ARM64 patch length")
    return original[:START]+data+original[END:]

if __name__=='__main__':
    src=Path('work/m1/system/framework/oat/arm64/services.odex').read_bytes()
    dest=patch(src)
    out=Path('repair/display')
    (out/'lux.bin').write_bytes(dest[START:END])
    (out/'services.odex').write_bytes(dest)
    print('offset',START,'length',END-START,'digest',sha256(dest).hexdigest())
