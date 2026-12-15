"""Generate a temporary boot trial only for ZL1-DVT1."""
from pathlib import Path
import struct,hashlib
b=bytearray(Path('scheduled.img').read_bytes())
assert hashlib.sha256(b).hexdigest()=='75a444e314343c547b1e1f94f66bc505b97da5f1b6c8086ac4673e293eae7b51'
d=Path('audit/zl1.dtb').read_bytes()
assert b.count(d)==1 and b'LE_ZL1-DVT1' in d
names=struct.unpack_from('>I',d,12)[0]
start=d.index(b'qcom,mdss_dsi_s6d6fa1_1080p_video\0')
prop=struct.pack('>IIII',3,4,d.index(b'qcom,mdss-dsi-panel-framerate\0',names)-names,57)
pos=b.index(d)+d.index(prop,start,start+256)+15
k,_,n=struct.unpack_from('<III',b,8)
assert 4096<pos<4096+k
b[pos]=60
off=4096+((k+4095)//4096)*4096
h=hashlib.sha1()
for p in (b[4096:4096+k],b[off:off+n],b''):
    h.update(p);h.update(struct.pack('<I',len(p)))
b[576:596]=h.digest()
Path('panel60.img').write_bytes(b)
print(pos,hashlib.sha256(b).hexdigest())
