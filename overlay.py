"""Offline, non-flashable overlay. Do not include boot images or installers."""
import json, re, zipfile, hashlib
from pathlib import Path
a=Path('audit')
def load(name):
    return json.loads((a/name).read_text())
hal=load('hal.json')
libs=load('extra.json')
assert not libs['unresolved']
issues=load('abi.json')
if issues: raise ValueError('Resolve missing ELF dependencies before packaging')
init=(a/'x720.init.rc').read_text()
init,n=re.subn(r'(?m)^service flash_recovery /system/bin/install-recovery.sh\n(?:[ \t]+[^\n]*\n)+','',init)
assert n==1 and 'install-recovery.sh' not in init
files={'ramdisk/init.rc':init.encode(),'ramdisk/init.environ.rc':Path('work/overlay/init.environ.rc').read_bytes()}
for name in sorted(set(hal)|set(libs['extra'])):
    assert name.endswith('.so')
    files['system/'+name]=(Path('work/eui')/name).read_bytes()
assert len(files)==83
manifest={k:hashlib.sha256(v).hexdigest() for k,v in files.items()}
with zipfile.ZipFile('overlay-v0.zip','w',zipfile.ZIP_DEFLATED) as out:
    for k,v in files.items():
        out.writestr(zipfile.ZipInfo(k),v,zipfile.ZIP_DEFLATED)
    out.writestr(zipfile.ZipInfo('manifest.json'),json.dumps(manifest,indent=2))
with zipfile.ZipFile('overlay-v0.zip') as z:
    assert not z.testzip()
    assert all(hashlib.sha256(z.read(k)).hexdigest()==h for k,h in manifest.items())
print('Checked',len(manifest),'files')
