"""Extract hardware module candidates and inspect their direct ELF dependencies."""
import json,re,subprocess
from pathlib import Path
audit=Path('audit')
base=Path('work/m1/system')
out=Path('work/eui')
def fs(command):
    return subprocess.run(['debugfs','-R',command,'eui.raw'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=True,text=True).stdout
def listing(folder):
    for line in fs('ls -p /'+folder).splitlines():
        fields=line.split('/')
        if len(fields)>=7 and fields[2].startswith('10') and re.fullmatch(r'[A-Za-z0-9_.+-]+\.so',fields[5]):
            yield fields[5]
def dump(src):
    target=out/src
    target.parent.mkdir(exist_ok=True,parents=True)
    if not target.exists():fs('dump /'+src+' '+str(target))
    if not target.is_file(): raise ValueError(src)
    return target
def deps(path):
    data=subprocess.check_output(['readelf','-d',path],text=True,stderr=subprocess.DEVNULL)
    return re.findall(r'\(NEEDED\).*?\[(.*?)\]',data)
report={}
for lib in ('lib','lib64'):
    dirs=[lib,'vendor/'+lib]
    libraries={n:d+'/'+n for d in dirs for n in listing(d)}
    for d in dirs:
        for name in listing(d+'/hw'):
            src=d+'/hw/'+name
            needs=deps(dump(src))
            missing=[n for n in needs if not any((base/f/n).is_file() for f in dirs)]
            report[src]={'donor_same_path':(base/src).is_file(),'needed':needs,
                         'missing_in_donor':missing,'eui_candidates':[libraries[n] for n in missing if n in libraries]}
(audit/'hal.json').write_text(json.dumps(report,indent=2))
print('EUI HALs',len(report),'with unmet direct dependencies',sum(bool(r['missing_in_donor']) for r in report.values()))
print('missing',sorted({n for r in report.values() for n in r['missing_in_donor']}))
if not report: raise ValueError('no HAL modules extracted')

services=json.loads((audit/'integration.json').read_text())['unresolved_eui_services_in_donor']
matches={}
for name,path in services.items():
    src=path.removeprefix('/system/')
    if src.startswith('/vendor/'):
        src=src[1:]
    if not re.fullmatch(r'(vendor/)?x?bin/[A-Za-z0-9_+.-]+',src): continue
    if 'Type: regular' in fs('stat /'+src):
        matches[name]=src
        if name != "flash_recovery": dump(src)
(audit/'service_candidates.json').write_text(json.dumps(matches,indent=2))
print('EUI service definitions backed by regular files',len(matches),'unique files',len(set(matches.values())))

# Keep all these binaries in an isolated tree until ABI checks pass.
extra=set()
unresolved={}
for lib in ('lib','lib64'):
    dirs=[lib,'vendor/'+lib]
    libraries={n:d+'/'+n for d in dirs for n in listing(d)}
    queue=[src for src in report if src.split('/')[-3]==lib]
    seen=set()
    while queue:
        src=queue.pop()
        if src in seen: continue
        seen.add(src)
        for n in deps(dump(src)):
            if any((base/d/n).is_file() for d in dirs) and not (lib=='lib' and n=='libarcsoft_beautyshot.so'):continue
            if n in libraries:
                extra.add(libraries[n])
                queue.append(libraries[n])
            else:unresolved.setdefault(src,[]).append(n)
(audit/'extra.json').write_text(json.dumps({'extra':sorted(extra),'unresolved':unresolved},indent=2))
print('Extra EUI libraries',len(extra),'still missing',unresolved)
