from pathlib import Path
import hashlib,subprocess,re,tarfile
r=Path('work/graphics')
r.mkdir(exist_ok=True)
def fs(cmd):
    return subprocess.check_output(['debugfs','-R',cmd,'eui.raw'],stderr=subprocess.DEVNULL,text=True)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
filters={'etc/firmware':r'a530.*'}
for lib in ('lib','lib64'):
    filters['vendor/'+lib+'/egl']=r'.*\.so'
    filters['vendor/'+lib]=r'lib(adreno_utils|gsl|llvm-glnext|llvm-qcom|sdmextension|qseed3|sdedrm|OpenCL|C2D2|c2d30-a5xx|c2d30_bltlib)\.so'
    filters[lib]=r'lib(memalloc|qdutils|qservice|sdmcore|sdmutils)\.so'
lines=[]
with tarfile.open('graphics.tar','w') as tar:
    for d,pat in filters.items():
        for line in fs('ls -p /'+d).splitlines():
            parts=line.split('/')
            if len(parts)<7 or not parts[2].startswith('10'): continue
            n=parts[5]
            if not re.fullmatch(pat,n) or not re.fullmatch('[A-Za-z0-9_.+-]+',n):continue
            rel=d+'/'+n
            dest=r/rel
            dest.parent.mkdir(exist_ok=True,parents=True)
            if not dest.exists(): fs('dump /'+rel+' '+str(dest))
            assert dest.stat().st_size==int(parts[6])
            m=Path('work/m1/system')/rel
            if m.exists() and sha(m)==sha(dest):continue
            if not m.exists():print('extra',rel)
            if n.endswith('.so'):
                deps=re.findall(r'NEEDED.*?\[(.*?)\]',subprocess.check_output(['readelf','-d',dest],text=True))
                lib='lib64' if 'lib64' in rel else 'lib'
                missing=[s for s in deps if not any((Path('work/m1/system')/sub/s).exists() for sub in (lib,'vendor/'+lib,'vendor/'+lib+'/egl'))]
                if missing: print('check',rel,missing)
            tar.add(dest,arcname=rel)
            lines.append(sha(dest)+'  '+rel)
Path('graphics.sha256').write_text('\n'.join(lines)+'\n')
print(len(lines),'changed files')
