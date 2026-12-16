"""Generate a separate trial image from the verified 60Hz IR build."""
import gzip,hashlib,struct
from pathlib import Path
from port.stage import ramdisk
src=Path('ir60stock.img').read_bytes()
assert hashlib.sha256(src).hexdigest()=='2bf7a99babc877712253bb1358042be8901f9676645d9d0b5f6db4191a74a29f'
old=ramdisk(src)
rc=b"""
service zl1pcc /system/bin/zl1-pcc
    class late_start
    user system
    group system graphics
    disabled
    oneshot

on property:sys.boot_completed=1
    start zl1pcc

on property:sys.zl1.rgb=*
    start zl1pcc
"""
changes={'init.target.rc':rc,'file_contexts':b'\n/system/bin/zl1-pcc    u:object_r:mm-pp-daemon_exec:s0\n'}
k,_,n=struct.unpack_from('<III',src,8)
off=4096+((k+4095)//4096)*4096
raw=gzip.decompress(src[off:off+n])
pos=0
expected=old.copy()
while raw[pos:pos+6]==b'070701':
    start=pos+110
    ns=int(raw[pos+94:pos+102],16)
    size=int(raw[pos+54:pos+62],16)
    p=(start+ns+3)&~3
    nxt=(p+size+3)&~3
    name=raw[start:start+ns-1].decode().removeprefix('./')
    if name in changes:
        data=expected[name]=old[name]+changes.pop(name)
        raw=raw[:pos+54]+f'{len(data):08x}'.encode()+raw[pos+62:p]+data+b'\0'*(-len(data)%4)+raw[nxt:]
        nxt=(p+len(data)+3)&~3
    pos=nxt
assert not changes
rd=gzip.compress(raw+b'\0'*(-len(raw)%512),compresslevel=6,mtime=0)
out=bytearray(src[:off]+rd+bytes(-len(rd)%4096))
struct.pack_into('<I',out,16,len(rd))
h=hashlib.sha1()
for x in (src[4096:4096+k],rd,b''):
    h.update(x);h.update(struct.pack('<I',len(x)))
out[576:596]=h.digest()
assert ramdisk(out)==expected and len(out)<67108864
Path('pcc60.img').write_bytes(out)
print(len(out),hashlib.sha256(out).hexdigest())
