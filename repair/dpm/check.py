from pathlib import Path
from zipfile import ZipFile
import struct,hashlib,os,sys
sys.path.insert(0,'.')
from odex_verify import verify_odex
src=Path('rc3-dpm/old')
dst=Path('rc3-dpm/new')
key='priv-app/KeyguardSmartisan/oat/arm64/KeyguardSmartisan.odex'
api='framework/oat/arm64/dpmapi.odex'
a=src/'framework/arm64/boot.art'
verify_odex(src/key,'charge-check/15/ok.odex',a)
for f,jar,name in [('rc3-dpm/218/ok.odex',src/'framework/dpmapi.jar','/system/framework/dpmapi.jar'),('charge-check/15/ok.odex','charge-check/charge.jar','/system/priv-app/KeyguardSmartisan/KeyguardSmartisan.apk')]:
 b=Path(f).read_bytes()[4096:]
 u=lambda i:struct.unpack_from('<I',b,i)[0]
 i=72+u(68);n=u(i)
 assert u(12)==2 and u(20)==1 and b[60:68]==a.read_bytes()[16:20]+a.read_bytes()[24:28]
 assert b[i+4:i+4+n]==name.encode() and u(i+4+n)==ZipFile(jar).getinfo('classes.dex').CRC
 assert b'image-location\0/system/framework/arm64/boot.art\0' in b[72:i] and b'pic\0true\0' in b[72:i]
 print(name,'CRC ISA ART OK')
if len(sys.argv)>1:
 def manifest(root):
  result={}
  for f in root.rglob('*'):
   stat=f.lstat()
   meta=(stat.st_mode,stat.st_uid,stat.st_gid,{k:os.getxattr(f,k,follow_symlinks=False) for k in os.listxattr(f,follow_symlinks=False)})
   val=os.readlink(f) if f.is_symlink() else hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None
   result[str(f.relative_to(root))]=(meta,val)
  return result
 x,y=map(manifest,(src,dst))
 delta={p for p in x.keys()|y.keys() if x.get(p)!=y.get(p)}
 print(len(x),len(y),sorted(delta)[:8])
 assert delta=={api,key}
 assert x[key][0]==y[key][0] and y[api][0]==x['framework/oat/arm64/com.qti.dpmframework.odex'][0]
 assert y[api][1]=='1257c2cc85ad4c29c154955178eebc22538ad41b7accb1c86e7533dd64ef6366'
 assert y[key][1]=='7123d373ea22a1e04dc0a6d12461ac9217d2244b080d529b809ffe62f952267f'
