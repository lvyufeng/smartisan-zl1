from pathlib import Path
p=Path('repair/s2/zl1.conf').read_bytes()
marker=b':platform MTP zl1\n'
assert p.count(marker)==1
# AKM polling, same gpio sentinel as the EUI AK09911 template.
p=p.replace(b':version 0x00010005', b':version 0x00010006')
p=p.replace(marker,marker+b'1941 0xFFFF 0x00010006\n2206 0xFFFF 0x00010006\n1984 0 0x00010006\n')
Path('repair/poll.conf').write_bytes(p)
