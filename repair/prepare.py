"""Collect zl1 camera modules and compare against the installed build manifest."""
import hashlib, json, re, subprocess, pathlib,tarfile
P=pathlib.Path
raw='repair/eui.raw'
base=P('repair/files')
base.mkdir(exist_ok=True)
def fs(cmd):
 return subprocess.check_output(['debugfs','-R',cmd,raw],stderr=subprocess.DEVNULL,text=True)
def items(folder):
 out={}
 for line in fs('ls -p /'+folder).splitlines():
  c=line.split('/')
  if len(c)>6 and c[2].startswith('10') and re.fullmatch('[A-Za-z0-9_.+-]+',c[5]):
   out[c[5]]=int(c[6])
 return out
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
folders={d:items(d) for d in ('vendor/lib','lib','etc/camera','bin','etc/sensors','vendor/lib64')}
old={n[8:]:h for h,n in (l.split('  ',1) for l in P('v4-fp.files').read_text().splitlines())}
names=['bin/mm-qcamera-daemon','lib/libmmcamera_interface.so','lib/libmm-qcamera.so','lib/libmmjpeg_interface.so','etc/camera/msm8996_camera.xml']
for name in folders['vendor/lib']:
 if re.fullmatch(r'lib(mmcamera.*|chromatix_.*(imx298|ov8865).*|actuator_(dw9800w|ak7371)|flash_pmic|mmjpeg|qomx_jpeg.*)\.so',name) and not re.search('imx(?!298)|ov(?!8865)[0-9]|s5k',name):
  names.append('vendor/lib/'+name)
for n in folders['etc/camera']:
 if n.startswith(('imx298','ov8865')) and n.endswith('.xml'):names.append('etc/camera/'+n)
def extract(n):
 f=base/n
 d,leaf=n.rsplit('/',1)
 if not f.exists():
  f.parent.mkdir(exist_ok=True,parents=True)
  fs('dump /'+n+' '+str(f))
 assert f.stat().st_size==folders[d][leaf],n
 return f
missing=set()
changed={}
for n in names:
 f=extract(n)
 h=sha(f)
 if old.get(n)!=h:changed[n]=h
 if n.endswith('.so') or n.startswith('bin/'):
  s=subprocess.check_output(['readelf','-d',f],text=True,stderr=subprocess.DEVNULL)
  for dep in re.findall(r'NEEDED.*?\[(.*?)\]',s):
   if not any(d+'/'+dep in old or d+'/'+dep in names for d in ('lib','vendor/lib')):
    missing.add(dep)
    for d in ('lib','vendor/lib'):
     if dep in folders[d]:
      names.append(d+'/'+dep)
      break
    else:raise RuntimeError('missing '+dep)
print('collected',len(names),'changed',len(changed),'new',sum(n not in old for n in changed),'extra',sorted(missing))
print('size',sum((base/n).stat().st_size for n in changed))
print('service and core', [n for n in changed if n.startswith(('bin/','lib/','vendor/lib/libmmcamera2_'))])
P('repair/delta.json').write_text(json.dumps({n:[old.get(n),h] for n,h in sorted(changed.items())},indent=1))
for key,ix in [('before',0),('after',1)]:
 P('repair/'+key+'.sha256').write_text(''.join(f'{[old.get(n),h][ix]}  {n}\n' for n,h in sorted(changed.items()) if ix or n in old))
with tarfile.open('repair/camera.tgz','w:gz',compresslevel=1) as t:
 for n in sorted(changed): t.add(base/n,arcname=n)
print('archive',sha(P('repair/camera.tgz')))
