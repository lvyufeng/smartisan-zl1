"""Prepare an offline classpath overlay and report missing service executables."""
from pathlib import Path
import re, json, difflib
a=Path('audit')
def env(tag):
    return dict(re.findall(r'^\s*export\s+(\w+)\s+([^\n]+)',(a/(tag+'.init.environ.rc')).read_text(),re.M))
def jars(t):
    return [v for k,val in env(t).items() if k in ('BOOTCLASSPATH','SYSTEMSERVERCLASSPATH') for v in val.split(':')]
def services(t):
    return {n:p for rc in a.glob(t+'.init*.rc') for n,p in re.findall(r'^service\s+(\S+)\s+(/(?:system|vendor)/\S+)',rc.read_text(errors='replace'),re.M)}
root=Path('work/m1/system')
links=json.loads((a/'symlinks.json').read_text())
def present(p):
    if p.startswith('/vendor/'):
        p='/system'+p
    return p in links or (root/p.removeprefix('/system/')).is_file()
donor=env('m1')
target=(a/'x720.init.environ.rc').read_text()
for k in ('BOOTCLASSPATH','SYSTEMSERVERCLASSPATH'):
    target,count=re.subn(r'(?m)^([ \t]*export[ \t]+'+k+r'[ \t]+).*$',lambda m:m[1]+donor[k],target)
    if count!=1: raise ValueError(k)
missing=[v for v in jars('m1') if not present(v)]
if missing: raise ValueError(missing)
out=Path('work/overlay')
out.mkdir(exist_ok=True)
(out/'init.environ.rc').write_text(target)
changes={k:v for k,v in services('x720').items() if not present(v)}
report={'donor_only':sorted(set(jars('m1'))-set(jars('x720'))),
        'eui_only':sorted(set(jars('x720'))-set(jars('m1'))),
        'unresolved_eui_services_in_donor':changes,
        'donor_only_services':sorted(services('m1').keys()-services('x720').keys())}
(a/'integration.json').write_text(json.dumps(report,indent=2))
print('Donor JAR paths checked',len(jars('m1')))
print('EUI service paths absent from donor',len(changes))
print('Framework differences',report['donor_only'],report['eui_only'])
