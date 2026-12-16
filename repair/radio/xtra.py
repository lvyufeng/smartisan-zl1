"""Enable only the three XTRA2 sources already present in both stock ROMs."""
from hashlib import sha256
from pathlib import Path
import re

base=Path("work/m1/system/etc/gps.conf").read_bytes()
assert sha256(base).hexdigest()=="1733e87ace34b44974f0360702f40c5847ed2bccb2d9379ac4ca5ea2e2ba8800"
assert not re.search(rb'(?m)^\s*XTRA_SERVER_',base)
out=base
for i in range(1,4):
    line=f"XTRA_SERVER_{i}=http://xtrapath{i}.izatcloud.net/xtra2.bin".encode()
    assert out.splitlines().count(b'#'+line)==1
    out=out.replace(b'#'+line,line.replace(b'http:',b'https:'))
assert sum(a!=b for a,b in zip(base.splitlines(),out.splitlines()))==3
Path("repair/radio/gps.conf").write_bytes(out)
print(sha256(out).hexdigest(),len(out))
