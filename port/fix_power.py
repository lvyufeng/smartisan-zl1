"""Apply the Le Pro3 PMIC key mapping to the stock M1 key layout."""
from hashlib import sha256
from pathlib import Path
src=Path('work/m1/system/usr/keylayout/qpnp_pon.kl').read_bytes()
if sha256(src).hexdigest()!='a7f982c998be5979a13ce11f4db953baaad5efba2fc16eb32a4b904d2e258e2b':
    raise ValueError('unexpected stock layout')
fixed=src.replace(b'key 116   HOME\n',b'key 116   POWER\n')
if sha256(fixed).hexdigest()!='a086840ef0eb7f83769471a8e9f349f43f10cb9589e236ed4c24c80595c2e329':
    raise ValueError('unexpected patched layout')
Path('qpnp_pon.kl').write_bytes(fixed)
