"""Build offline ext4 userspace with Android 6 era ext4 features."""
import sys,os,shutil,json,zipfile,subprocess,re,stat,hashlib
from pathlib import Path
def run(*args,**kw):
    return subprocess.run(args,check=True,**kw)
fp='--fingerprint' in sys.argv
v4='--v4' in sys.argv or fp
r=Path('work/trial')
if r.exists(): shutil.rmtree(r)
shutil.copytree('work/m1/system',r)
with zipfile.ZipFile('overlay-v0.zip') as z:
    for n in z.namelist():
        if n.startswith('system/'):
            p=r/n[7:]
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(z.read(n))
for name in ('etc/thermal-engine.conf','usr/keylayout/gpio-keys.kl','usr/keylayout/synaptics_dsx.kl','etc/audio_platform_info.xml','etc/mixer_paths.xml','etc/mixer_paths_tasha.xml','etc/mixer_paths_letv.xml','etc/init.qcom.audio.sh','bin/set_wifi_mac','vendor/bin/thermal-engine'):
    p=r/name
    p.unlink(missing_ok=True)
    run('debugfs','-R',f'dump /{name} {p}','v3.raw' if v4 else 'eui.raw')
    assert p.is_file() and p.stat().st_size
v3='--v3' in sys.argv or v4
v2='--graphics' in sys.argv or v3
if v2:
    files=Path('graphics.sha256').read_text().splitlines()
    assert len(files)==44
    for line in files:
        checksum,name=line.split('  ',1)
        assert (r/name).resolve().is_relative_to(r.resolve()) and (r/name).is_file()
        payload=(Path('work/graphics')/name).read_bytes()
        assert hashlib.sha256(payload).hexdigest()==checksum
        (r/name).write_bytes(payload)
    expected={n[8:]:h for h,n in (line.split('  ',1) for line in Path('trial.files').read_text().splitlines())}
    expected.update({n:h for h,n in (line.split('  ',1) for line in files)})
if v3:
    additions={'etc/permissions/android.hardware.consumerir.xml':Path(__file__).resolve().parent / 'permissions/android.hardware.consumerir.xml'}
    for lib in ('lib','lib64'):
        additions[lib+'/hw/sensors.msm8996.so']=Path('work/m1/system')/lib/'hw/sensors.msm8996.so'
        additions[lib+'/libbinder.so']=Path('work/compat')/lib/'libbinder.so'
    for name,src in additions.items():
        data=src.read_bytes()
        (r/name).write_bytes(data)
        expected[name]=hashlib.sha256(data).hexdigest()
if v4:
    extra=['lib/modules/qca_cld/qca_cld_wlan.ko','etc/firmware/wlan/qca_cld/WCNSS_cfg.dat','etc/wifi/WCNSS_qcom_cfg.ini','etc/wifi/p2p_supplicant_overlay.conf','etc/wifi/wpa_supplicant_overlay.conf','lib64/hw/lights.zl1base.so','lib64/hw/lights.msm8996.so']
    new_files={n:Path('work/fix14')/Path(n).name for n in extra}
    new_files['etc/init.qcom.post_boot.sh']=Path('work/compat/init.qcom.post_boot.sh')
    new_files['priv-app/ZL1LocalSetup/LocalSetup.apk']=Path('offline/LocalSetup.apk')
    if fp:
        for name in ['bin/fingerprintd','bin/gx_fpd','lib64/libfpservice5118m.so','etc/permissions/android.hardware.fingerprint.xml']:
            new_files[name]=Path('work/fp')/Path(name).name
    if fp or '--power-key' in sys.argv: new_files['usr/keylayout/qpnp_pon.kl']=Path('qpnp_pon.kl')
    for n,src in new_files.items():
        (r/n).parent.mkdir(exist_ok=True,parents=True)
        (r/n).write_bytes(src.read_bytes())
        expected[n]=hashlib.sha256(src.read_bytes()).hexdigest()
    (r/'etc/zl1-original').mkdir()
    (r/'app/SetupWizard').rename(r/'etc/zl1-original/SetupWizard')
    for n in list(expected):
        if n.startswith('app/SetupWizard/'):
            expected['etc/zl1-original/'+n[4:]]=expected.pop(n)
prop=r/'build.prop'

text=prop.read_text()
text=re.sub(r'(?m)^ro.product.device=.*','ro.product.device=le_zl1',text)
text=re.sub(r'(?m)^ro.product.model=.*','ro.product.model=Le Pro3',text)
prop.write_text(text)
script=zipfile.ZipFile('m1.zip').read('META-INF/com/google/android/updater-script').decode()
meta=[]
for kind,path,fields in re.findall(r'(?m)^set_metadata(_recursive)?\("(/system[^"]*)", (.*?)\);',script):
    meta.append((kind,path,dict(re.findall(r'"(\w+)", ([0-9]+)',fields))))
links=json.loads(Path('audit/symlinks.json').read_text())
for n,t in links.items():
    p=r/n[8:]
    assert n.startswith('/system/') and p.resolve().is_relative_to(r.resolve())
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists(): p.symlink_to(t)
labels=Path('audit/labels')
labels.mkdir(exist_ok=True)
rules=[]
for line in Path('audit/x720.file_contexts').read_text().splitlines():
    if line.startswith('/system'):
        fields=line.split('#')[0].split()
        rules.append((re.compile(fields[0]),fields[-1],fields[1] if len(fields)==3 else None))
def label(path,typ):
    context='u:object_r:system_file:s0'
    for pattern,c,t in rules:
        if (not t or t==typ) and pattern.fullmatch(path):
            context=c
    assert re.fullmatch('[a-zA-Z0-9_:-]+',context),context
    f=labels/context
    if not f.exists():f.write_bytes(context.encode()+b'\0')
    return f
with open('audit/labels.cmd','w') as f:
    for p in [r,*r.rglob('*')]:
        rel='/' if p==r else '/'+p.relative_to(r).as_posix()
        path='/system'+rel.rstrip('/')
        typ='-l' if p.is_symlink() else '-d' if p.is_dir() else '--'
        if typ!='-l':
            props={}
            for rec,k,v in meta:
                if path==k or (rec and path.startswith(k+'/')):props.update(v)
            mode=props.get('mode',props['dmode' if typ=='-d' else 'fmode'])
            os.chown(p,int(props['uid']),int(props['gid']))
            os.chmod(p,int(mode,8))
        assert not any(c in rel for c in '"\n')
        print(f'ea_set -f {label(path,typ)} "{rel}" security.selinux',file=f)
if v2:
    with Path('v4-fp.files' if fp else 'v4-power.files' if '--power-key' in sys.argv else 'v4.files' if v4 else 'v3.files' if v3 else 'v2.files').open('w') as manifest:
        for p in sorted(r.rglob('*')):
            if p.is_symlink() or not p.is_file():continue
            name=p.relative_to(r).as_posix()
            with p.open('rb') as src: h=hashlib.file_digest(src,'sha256').hexdigest()
            assert h==expected.pop(name),name
            print(h,' /system/'+name,file=manifest)
    assert not expected
run('setcap','cap_setuid,cap_setgid+ep',r/'bin/run-as')
for bad in ['bin/install-recovery.sh','recovery-from-boot.p','priv-app/SmartisanUpdater']:
    assert not (r/bad).exists()
img=Path('trial-system.raw')
img.unlink(missing_ok=True)
run('mkfs.ext4','-q','-F','-L','system','-b','4096','-I','256','-N','65536','-m','0','-O','^64bit,^metadata_csum,^orphan_file','-E','lazy_itable_init=0,lazy_journal_init=0','-d',r,img,'1048576')
with open('audit/labels.log','w') as err:
    run('debugfs','-w','-f','audit/labels.cmd',img,stdout=subprocess.DEVNULL,stderr=err)
errors=Path('audit/labels.log').read_text().splitlines()[1:]
assert not errors,errors[:5]
run('e2fsck','-fn',img)
run('setcap','-r',r/'bin/run-as')
shutil.rmtree(r)
run('img2simg',img,'system-v4-fp.sparse' if fp else 'system-v4-power.sparse' if '--power-key' in sys.argv else 'system-v4.sparse' if v4 else 'system-v3.sparse' if v3 else 'system-v2.sparse' if v2 else 'trial-system.sparse')
print('system image built')
