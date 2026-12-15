from pathlib import Path
p=Path('repair/s2/zl1.conf').read_bytes()
marker=b':platform MTP zl1\n'
assert p.count(marker)==1 and b'1900 0 0x00010004' in p
p=p.replace(b':version 0x00010005', b':version 0x00010008')
p=p.replace(marker,marker+b'1941 119 0x00010008\n2206 119 0x00010008\n1984 5 0x00010008\n1900 0 0x00010008\n1901 2 0x00010008\n')
Path('repair/reprobe.conf').write_bytes(p)
