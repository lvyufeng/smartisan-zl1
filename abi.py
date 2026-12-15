"""Report strong undefined symbol names missing from the candidate dependency tree."""
from pathlib import Path
import subprocess,re,json,functools
a=Path('audit')
hal=json.loads((a/'hal.json').read_text())
extra=json.loads((a/'extra.json').read_text())['extra']
eui=Path('work/eui')
donor=Path('work/m1/system')
@functools.cache
def info(p):
    data=subprocess.check_output(['readelf','-W','--dyn-syms','-d',p],text=True,errors='replace',stderr=subprocess.DEVNULL)
    need=re.findall(r'\(NEEDED\).*?\[(.*?)\]',data)
    imports=set()
    exports=set()
    for line in data.splitlines():
        v=line.split()
        if len(v)<8 or not v[0].endswith(':') or v[4] not in ('GLOBAL','WEAK'):continue
        sym=v[7].split('@')[0]
        if v[6]=='UND':
            if v[4]=='GLOBAL':imports.add(sym)
        elif v[5] in ('DEFAULT','PROTECTED'):exports.add(sym)
    return need,imports,exports
issues={}
for src in list(hal)+extra:
    lib=src.split('/')[-3] if src in hal else src.split('/')[-2]
    queue=[eui/src]
    seen=set()
    exported=set()
    absent=set()
    while queue:
        p=queue.pop()
        if p in seen: continue
        seen.add(p)
        need,_,symbols=info(p)
        exported.update(symbols)
        for n in need:
            choices=[root/d/n for root in (eui,donor) for d in (lib,'vendor/'+lib)]
            dest=next((v for v in choices if v.is_file()),None)
            if dest:queue.append(dest)
            else:absent.add(n)
    missing=info(eui/src)[1]-exported
    if missing or absent:
        issues[src]={'symbols':sorted(missing),'libraries':sorted(absent)}
(a/'abi.json').write_text(json.dumps(issues,indent=2))
print('Checked',len(hal)+len(extra),'objects. Issues',len(issues))
for src,r in list(issues.items())[:10]:
    print(src,len(r['symbols']),r['symbols'][:2],r['libraries'][:3])
