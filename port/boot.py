"""Assemble Android v0 boot image from the zl1 kernel and its original newc records."""
import sys,gzip,hashlib,struct,zipfile
from pathlib import Path
from stage import ramdisk
b=zipfile.ZipFile('x720.zip').read('boot.img')
k,_,n,_,second,_,_,page,dt=struct.unpack_from('<9I',b,8)
assert (second,page,dt)==(0,4096,0)
off=page+((k+page-1)//page)*page
kernel=b[page:page+k]
old=ramdisk(b)
raw=gzip.decompress(b[off:off+n])
z=zipfile.ZipFile('overlay-v0.zip')
replace={p:z.read('ramdisk/'+p) for p in ('init.rc','init.environ.rc')}
fingerprint = '--fingerprint' in sys.argv
candidate = '--candidate' in sys.argv
health = '--health' in sys.argv or candidate
debug11 = '--debug11' in sys.argv or health
debug10 = '--debug10' in sys.argv or debug11
debug6 = '--debug6' in sys.argv or debug10
debug5 = '--debug5' in sys.argv or debug6
debug4 = '--debug4' in sys.argv or debug5
debug3 = '--debug3' in sys.argv or debug4
diagnostic = '--diagnostic' in sys.argv or debug3
if diagnostic and not candidate:
    replace['init.rc']+=b'''
on post-fs-data
    mkdir /data/misc/logd 0700 logd log
    start logcatd
    write /cache/zl1-postfs 1

on boot
    write /cache/zl1-boot 1

on property:sys.boot_completed=1
    write /cache/zl1-complete 1
'''
    replace['init.rc']=replace['init.rc'].replace(b'logcat -r 4096 -n 256', b'logcat -r 2048 -n 4')
if debug3 and not fingerprint:
    import re
    replace['init.letv.rc'],count=re.subn(rb'(?m)^service gx_fpd /system/bin/gx_fpd\n(?:[ \t]+[^\n]*\n)+',b'',old['init.letv.rc'])
    assert count==1
if debug3 and not candidate:
    replace['init.rc']=replace['init.rc'].replace(b'-b all -v threadtime -v usec -v printable',b'-b main -b system -b crash -v threadtime')
    replace['init.rc']+=b'\non boot\n    setprop sys.usb.config adb\n'
    assert b'ro.adb.secure=1' in old['default.prop'] and b'ro.secure=1' in old['default.prop']
    assert 'adb_keys' not in old
    replace['adb_keys']=Path('/root/.android/adbkey.pub').read_bytes().strip()+b'\n'
if debug4 and not candidate:
    replace['default.prop']=old['default.prop'].replace(b'persist.sys.usb.config=none',b'persist.sys.usb.config=adb')
    replace['init.rc']+=b'''
service zl1_log /system/bin/logcat -b main -b system -b crash -v threadtime -f /data/local/tmp/zl1-log -r 2048 -n 3
    class late_start
    user shell
    group shell log
    seclabel u:r:shell:s0

on property:init.svc.bootanim=running
    write /cache/zl1-animation 1
    setprop sys.usb.config adb
    start adbd

on property:init.svc.zygote=restarting
    write /cache/zl1-zygote-restart 1

on property:init.svc.adbd=running
    write /cache/zl1-adbd 1

on property:init.svc.zl1_log=running
    write /cache/zl1-logging 1
'''
if debug5: replace['sepolicy']=Path('audit/zl1-framework.sepolicy').read_bytes()
if debug6:
    mappings={'smtops':'appops','sidebar':'statusbar','icon':'package','assetredirection':'uimode','tpassword':'lock_settings','audio_loopback':'mediaserver'}
    contexts=''.join(f'{k} u:object_r:{v}_service:s0\n' for k,v in mappings.items()).encode()
    replace['service_contexts']=contexts+old['service_contexts']
if debug10:
    anchor=b'    mkdir /dev/cpuset\n'
    assert replace['init.rc'].count(anchor)==1
    replace['init.rc']=replace['init.rc'].replace(anchor,b'''    mkdir /dev/cpuctl/bg_3rd_app
    chown system system /dev/cpuctl/bg_3rd_app/tasks
    chmod 0664 /dev/cpuctl/bg_3rd_app/tasks
    write /dev/cpuctl/bg_3rd_app/cpu.shares 26
    symlink /dev/cpuctl /dev/blkio
''' +anchor)
if debug11:
    rc=replace['init.rc']
    left=rc.index(b'    symlink /dev/cpuctl /dev/blkio')
    right=rc.index(b'    # change for usb typec',left)
    groups=b'''    mkdir /dev/blkio
    mount none /dev/cpuctl /dev/blkio bind
    mkdir /dev/cpuset
    mount none /dev/cpuctl /dev/cpuset bind
'''
    for name,weight in [('foreground',1024),('foreground/boost',1024),('background',52),('system-background',52),('dex2oat',52)]:
        directory='/dev/cpuctl/'+name
        groups+=f'    mkdir {directory}\n    write {directory}/cpu.shares {weight}\n    chown system system {directory}/tasks\n    chmod 0664 {directory}/tasks\n'.encode()
    replace['init.rc']=rc[:left]+groups+rc[right:]
if health:
    donor=ramdisk(zipfile.ZipFile('m1.zip').read('boot.img'))
    replace['sbin/healthd']=donor['sbin/healthd']
if '--standard-fp' in sys.argv:
    replace['init.target.rc']=old['init.target.rc'].replace(b'service fingerprintd /system/bin/fingerprintd\n',b'service fingerprintd /system/bin/fingerprintd.zl1\n')
    replace['file_contexts']=old['file_contexts']+b'\n/system/bin/fingerprintd[.]zl1 u:object_r:fingerprintd_exec:s0\n'
schedule = '--schedule' in sys.argv
if schedule:
    assert '--standard-fp' in sys.argv
    node = b'chmod 0664 /dev/cpuctl/bg_3rd_app/tasks'
    assert replace['init.rc'].count(node) == 1
    replace['init.rc'] = replace['init.rc'].replace(node, node.replace(b'0664', b'0666'))
def pad(x,a):
    return x+b'\0'*(-len(x)%a)
new=bytearray()
pos=0
while True:
    head=bytearray(raw[pos:pos+110])
    assert head[:6]==b'070701'
    length=int(head[54:62],16)
    ns=int(head[94:102],16)
    path=raw[pos+110:pos+110+ns-1].decode().removeprefix('./')
    start=(pos+110+ns+3)&~3
    if debug3 and not candidate and path=='TRAILER!!!':
        v=replace['adb_keys']
        fields=[0xafff,0o100644,0,0,1,0,len(v),0,0,0,0,9,0]
        record=b'070701'+b''.join(f'{num:08x}'.encode() for num in fields)+b'adb_keys\0'
        new.extend(pad(record,4)+pad(v,4))
    data=replace.get(path,raw[start:start+length])
    head[54:62]=f'{len(data):08x}'.encode()
    new.extend(head+raw[pos+110:start]+pad(data,4))
    pos=(start+length+3)&~3
    if path=='TRAILER!!!':break
rd=gzip.compress(pad(new,512),compresslevel=6,mtime=0)
out=bytearray(b[:off]+pad(rd,page))
struct.pack_into('<I',out,16,len(rd))
sha=hashlib.sha1()
for part in (kernel,rd,b''):
    sha.update(part)
    sha.update(struct.pack('<I',len(part)))
out[576:608]=sha.digest()+bytes(12)
assert ramdisk(out)==dict(old,**replace) and out[page:page+k]==kernel
assert len(out)<67108864 and b'flash_recovery' not in replace['init.rc']
if fingerprint:
    assert health and ramdisk(out)['init.letv.rc']==old['init.letv.rc']
    assert b'service gx_fpd /system/bin/gx_fpd' in old['init.letv.rc']
standardfp = '--standard-fp' in sys.argv
if standardfp:
    assert fingerprint and candidate
    assert b'service fingerprintd /system/bin/fingerprintd\n' in old['init.target.rc']
if candidate:
    assert 'adb_keys' not in ramdisk(out) and ramdisk(out)['default.prop']==old['default.prop']
    assert b'zl1_log' not in replace['init.rc'] and b'/cache/zl1' not in replace['init.rc']
if schedule:
    reference = ramdisk(Path('fp-standard.img').read_bytes())
    reference['init.rc'] = reference['init.rc'].replace(node, node.replace(b'0664', b'0666'))
    assert reference == ramdisk(out)
Path('scheduled.img' if schedule else 'fp-standard.img' if standardfp else 'fp.img' if fingerprint and candidate else 'fp-test.img' if fingerprint else 'candidate.img' if candidate else 'trial-health.img' if health else 'trial-debug11.img' if debug11 else 'trial-debug10.img' if debug10 else 'trial-debug6.img' if debug6 else 'trial-debug5.img' if debug5 else 'trial-debug4.img' if debug4 else 'trial-debug3.img' if debug3 else 'trial-diag.img' if diagnostic else 'trial-boot.img').write_bytes(out)
print(len(out),hashlib.sha256(out).hexdigest())
