"""Enable 512 MiB LZO swap on the existing RAM-backed zl1 block device."""
import gzip,hashlib,struct
from pathlib import Path
from port.stage import ramdisk
src=Path("lux60.img").read_bytes()
assert hashlib.sha256(src).hexdigest()=="74220fb30adb2db6b6fec958054d4721f5eddceed4e18364e83ef38bbb81a40b"
old=ramdisk(src)
assert b"swapon_all" in old["init"] and b"zramsize=" in old["init"]
assert b"swap" not in old["fstab.qcom"]
# One boot event, after /system is mounted. Keep stock VM swappiness.
changes={
    "fstab.qcom":old["fstab.qcom"]+b"\n/dev/block/zram0 none swap defaults zramsize=536870912\n",
    "init.target.rc":old["init.target.rc"]+b"""
on boot
    write /sys/block/zram0/max_comp_streams 2
    swapon_all /fstab.qcom
    write /proc/sys/vm/page-cluster 0
"""
}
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
        data=expected[name]=changes.pop(name)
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
Path('zram512.img').write_bytes(out)
print(len(out),hashlib.sha256(out).hexdigest())
