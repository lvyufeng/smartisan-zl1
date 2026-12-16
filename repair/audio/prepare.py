"""Stage the matching 026S audio data on the ROM build host. No device writes."""
from pathlib import Path
from hashlib import sha256
import subprocess,tarfile,re
root=Path("repair/audio")
base=Path("work/m1/system")
firmware=Path("repair/eui.raw")
out=root/"system"
old={name.removeprefix("/system/"):h for h,name in
     (line.split() for line in Path("v4-fp.files").read_text().splitlines())}
def digest(f):return sha256(f.read_bytes()).hexdigest()
def extract(name):
    f=out/name
    f.parent.mkdir(parents=True,exist_ok=True)
    if f.exists():f.unlink()
    subprocess.run(["debugfs","-R","dump /"+name+" "+str(f),firmware],check=True,stderr=subprocess.PIPE)
    if not f.stat().st_size:raise ValueError(name)
    return f
def symbols(f):
    lines=subprocess.check_output(['readelf','--dyn-syms','--wide',f],stderr=subprocess.DEVNULL,text=True)
    return {s[7].split('@')[0] for s in map(str.split,lines.splitlines()) if len(s)>7 and s[4] in ('WEAK','GLOBAL') and s[6]!='UND'}
paths=[]
for profile in ('Bluetooth','General','Global','Handset','Hdmi','Headset','Speaker'):
    for prefix in ('','letv/'):
        paths.append('etc/acdbdata/MTP/'+prefix+'MTP_'+profile+'_cal.acdb')
for arch in ('vendor/lib/','vendor/lib64/'):
    for lib in ('libacdbloader.so','libaudcal.so','libhwdaphal.so'):
        paths.append(arch+lib)
paths.extend(['vendor/etc/audio_output_policy_letv.conf','vendor/lib/libdlbdapstorage.so',
              'vendor/lib/soundfx/libswdap.so','vendor/etc/dolby/dax-default.xml'])
for name in paths:
    f=extract(name)
    if name.endswith('.so') and name in old:
        missing=symbols(base/name)-symbols(f)
        if missing:raise ValueError((name,sorted(missing)[:10]))
name='vendor/etc/audio_effects.conf'
origin=(base/name).read_text()
donor=extract(name)
text=donor.read_text()
for section in ('libraries','effects'):
    section+=' {'
    assert origin.count('\n'+section)==1
    block=text.split('\n'+section,1)[1].split('\n}',1)[0]
    ds=re.search(r'(?m)^  ds \{[^{}]+\}',block).group()
    origin=origin.replace('\n'+section,'\n'+section+'\n'+ds,1)
assert origin.count('9d4921da-8225-4f29-aefa-39537a04bcaa')==1
donor.write_text(origin)
paths.append(name)
changes=sorted(n for n in paths if digest(out/n)!=old.get(n))
for prefix,folder,names in [('before',base,[n for n in changes if n in old]),('after',out,changes)]:
    with tarfile.open(root/(prefix+'.tgz'),'w:gz') as tar,(root/(prefix+'.sha256')).open('w') as manifest:
        for n in names:
            f=folder/n
            if prefix=='before' and digest(f)!=old[n]:raise ValueError(n)
            print(digest(f),n,sep='  ',file=manifest)
            tar.add(f,arcname=n)
    print(prefix,len(names),digest(root/(prefix+'.tgz')),(root/(prefix+'.tgz')).stat().st_size)
