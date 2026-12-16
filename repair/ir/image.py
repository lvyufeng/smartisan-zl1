from pathlib import Path
import struct,hashlib,gzip,xml.etree.ElementTree as ET
from port.stage import ramdisk
ir=Path("repair/ir")
b=Path("panel60.img").read_bytes()
assert hashlib.sha256(b).hexdigest()=="e156e76e4e4071bd3d6803d78cd516b8a11e40e32993cd5d51f1a32185fc5a17"
old=ramdisk(b)
orig=Path('work/m1/system/etc/security/mac_permissions.xml').read_bytes()
assert hashlib.sha256(orig).hexdigest()=='21f4d9a06f32cefb8efda28dc6971f4a34b2e3cc30485ea539925ee78ef1da20'
xml=ET.fromstring(orig)
cert=bytes.fromhex(next(s for s in ET.parse(ir/'eui.xml').findall('signer') if s.find('seinfo') is not None and s.find('seinfo').get('value')=='platform').get('signature'))
assert hashlib.sha256(cert).hexdigest()=='69319f0956c566f6a159cfe802a7d4b4e5c4a1dc7ba434cfa6665e2f0bda3168'
contexts=old['seapp_contexts']+b'\n'
for pkg,der,label,domain in [('com.uei.quicksetsdk.letv',cert,'zlquickset','quicksetsdk_app'),('org.zl1.remote',(ir/'remote.der').read_bytes(),'zlremote','remotecontrol_app')]:
    signer=ET.SubElement(xml,'signer',signature=der.hex())
    ET.SubElement(ET.SubElement(signer,'package',name=pkg),'seinfo',value=label)
    assert ('domain='+domain+' ').encode() in contexts
    contexts+=f'user=_app seinfo={label} name={pkg} domain={domain} type=app_data_file\n'.encode()
ET.SubElement(ET.SubElement(signer,"package",name="com.letv.android.remotecontrol"),"seinfo",value="zlremote")
contexts+=b"user=_app seinfo=zlremote name=com.letv.android.remotecontrol domain=remotecontrol_app type=app_data_file\n"
ET.ElementTree(xml).write(ir/'mac.xml',encoding='utf-8',xml_declaration=True)
k,_,n=struct.unpack_from('<III',b,8)
off=4096+((k+4095)//4096)*4096
raw=gzip.decompress(b[off:off+n])
pos=0
while raw[pos:pos+6]==b'070701':
    start=pos+110
    ns=int(raw[pos+94:pos+102],16)
    size=int(raw[pos+54:pos+62],16)
    p=(start+ns+3)&~3
    nxt=(p+size+3)&~3
    if raw[start:start+ns-1].endswith(b'seapp_contexts'):
        assert raw[p:p+size]==old['seapp_contexts']
        raw=raw[:pos+54]+f'{len(contexts):08x}'.encode()+raw[pos+62:p]+contexts+b'\0'*(-len(contexts)%4)+raw[nxt:]
        break
    pos=nxt
rd=gzip.compress(raw+b'\0'*(-len(raw)%512),compresslevel=6,mtime=0)
out=bytearray(b[:off]+rd+bytes(-len(rd)%4096))
struct.pack_into('<I',out,16,len(rd))
h=hashlib.sha1()
for x in (b[4096:4096+k],rd,b''):
    h.update(x);h.update(struct.pack('<I',len(x)))
out[576:596]=h.digest()
assert ramdisk(out)==dict(old,seapp_contexts=contexts)
Path('ir60stock.img').write_bytes(out)
