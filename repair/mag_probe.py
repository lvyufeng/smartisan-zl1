"""Trial for the old QCOM registry parser. No direct writes to sns.reg."""
from pathlib import Path
from hashlib import sha256
src=Path("repair/reprobe.conf").read_bytes()
assert sha256(src).hexdigest()=="4da4567d6d8a0767b2d375ecf5ee4bf1ee6801638efefc6730e1959249f1e9a4"
anchor=b":platform MTP zl1\n"
assert src.count(anchor)==1
extra=b"1936 3021 0x0001000a\n1937 10009 0x0001000a\n1900 0 0x0001000b\n"
data=src.replace(b":version 0x00010008",b":version 0x0001000a").replace(anchor,anchor+extra)
Path("repair/probe.conf").write_bytes(data)
print(sha256(data).hexdigest())
