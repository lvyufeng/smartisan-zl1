from pathlib import Path
import hashlib,os,stat
root=Path('rc3-dpm/new').resolve()
assert root.is_mount() and root!=Path('/')
def item(p):
 f=root/p
 assert f.resolve()==f and f.is_relative_to(root)
 return f
def check(f,d):
 assert hashlib.sha256(f.read_bytes()).hexdigest()==d
key=item('priv-app/KeyguardSmartisan/oat/arm64/KeyguardSmartisan.odex')
api=item('framework/oat/arm64/dpmapi.odex')
ref=api.with_name('com.qti.dpmframework.odex')
check(key,'ab6c26deb54350d7d493700010e67deb9e8cf469885aa3732f645370bb3b230d')
check(item('framework/dpmapi.jar'),'271b484eb77206fa3e5613d8196d87ab82f3203ea9add4d0265e09c8bbf382a2')
check(item('framework/arm64/boot.art'),'a20158542ee93dce1c43b59fb4d0c396e6f486bbd6513cc6a6bc406920e6bcbf')
d=Path('rc3-dpm/218/ok.odex')
k=Path('charge-check/15/ok.odex')
check(d,'1257c2cc85ad4c29c154955178eebc22538ad41b7accb1c86e7533dd64ef6366')
check(k,'7123d373ea22a1e04dc0a6d12461ac9217d2244b080d529b809ffe62f952267f')
assert key.stat().st_nlink==1
with api.open('xb') as f:f.write(d.read_bytes())
s=ref.stat()
os.chown(api,s.st_uid,s.st_gid)
api.chmod(stat.S_IMODE(s.st_mode))
os.setxattr(api,'security.selinux',os.getxattr(ref,'security.selinux'))
key.write_bytes(k.read_bytes())
