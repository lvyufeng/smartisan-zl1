"""Replace the X720 engineering default with charge-only USB on zl1."""
import gzip,hashlib,struct
from pathlib import Path
from port.stage import ramdisk
src=Path("zram512.img").read_bytes()
assert hashlib.sha256(src).hexdigest()=="602abfd5c99cba0de00865a7495b5034cc0745aee4305c43ed86ab3e904a531a"
old=ramdisk(src)
rc=old["init.letv.usb.rc"]
assert b"sys.usb.config=charge_only" not in rc
legacy=b"diag,serial_cdev,serial_tty,rmnet_ipa,mass_storage"
for suffix in (b"",b",adb"):
    key=b"on property:sys.usb.config="+legacy+suffix+b"\n"
    assert rc.count(key)==1
    start=rc.index(key)
    end=rc.index(b"\n\n",start)
    # Never add ADB unless the previous configuration explicitly enabled it.
    new=b"charge_only"+suffix
    rc=rc[:start]+key+b"    setprop persist.sys.usb.config "+new+rc[end:]
    rc+=b"\non property:sys.usb.config="+new+b"\n"
    if suffix:
        body=old["init.usb.rc"].split(b"on property:sys.usb.config=adb && property:sys.usb.configfs=0\n")[1].split(b"\n\n")[0]
        body=body.replace(b"functions ${sys.usb.config}",b"functions adb")
        assert b"functions adb" in body
    else:
        body=old["init.letv.usb.rc"].split(b"on property:sys.usb.config=charging\n")[1].split(b"\n\n")[0]
        body=body.replace(b"functions mtp",b"functions charging")
        assert b"functions charging" in body
    rc+=body+b"\n"
changes={"init.letv.usb.rc":rc}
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
Path('usb60.img').write_bytes(out)
print(len(out),hashlib.sha256(out).hexdigest())
