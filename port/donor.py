"""Extract the donor userspace only. No update binaries or partition operations."""
from pathlib import Path
import hashlib, json, zipfile, re
from stage import check

root = Path('work/m1/system')
root.mkdir(parents=True, exist_ok=True)
check(Path('m1.zip'),'cc97fb2923bc979da962ce442ed2855154af54dafdbfaea94507c821d9400802')
manifest = {}
with zipfile.ZipFile('m1.zip') as z:
    for f in z.infolist():
        if not f.filename.startswith('system/') or f.is_dir():
            continue
        name=f.filename[7:]
        if name in ('recovery-from-boot.p','bin/install-recovery.sh') or name.startswith('priv-app/SmartisanUpdater/'):
            continue
        path=root/name
        if not path.resolve().is_relative_to(root.resolve()) or name in manifest:
            raise ValueError(name)
        data=z.read(f)
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
        manifest[name]=hashlib.sha256(data).hexdigest()
    script=z.read('META-INF/com/google/android/updater-script').decode()
    links={}
    for group in re.findall(r'^symlink\((.*?)\);',script,re.M|re.S):
        target,*names=re.findall(r'"(.*?)"',group)
        links.update({n:target for n in names if n.startswith('/system/')})
    Path('audit/symlinks.json').write_text(json.dumps(links,indent=1))
Path('audit/donor.sha256.json').write_text(json.dumps(manifest,indent=1))
print('files',len(manifest),'symlinks recorded',len(links))
for name in ('LauncherSmartisanNew','TextBoom','Sidebar','IdeaPills','SystemUISmartisan'):
    apk=next(root.glob('*/'+name+'/'+name+'.apk'))
    with zipfile.ZipFile(apk) as z:
        print(name,'dex', 'classes.dex' in z.namelist(),'odex',len(list(apk.parent.rglob('*.odex'))))
